// Command wk coordinates many agent worktrees of one repository: it holds the
// gate queue (a fixed number of places per gate class) and the repository's
// configuration. See README.md.
package main

import (
	"errors"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"strings"
	"time"

	"wk/internal/clock"
	"wk/internal/config"
	"wk/internal/slots"
	"wk/internal/state"
)

// Exit codes.
const (
	exitOK       = 0
	exitError    = 1 // configuration, state or file system problem
	exitUsage    = 2 // bad command line
	exitConflict = 3 // the request is valid but someone else holds what it needs
)

const usage = `usage: wk [--repo NAME] <command> [arguments]

commands:
  config show                       print the effective configuration
  slots                             list gate classes and who holds their places
  slot take <class> <holder> [--for DURATION]
                                    take or renew a place in a gate class
  slot drop <class> <holder>        give a place back
`

func main() {
	os.Exit(run(os.Args[1:], os.Stdout, os.Stderr))
}

// usageError is a command line mistake; it exits with status 2.
type usageError struct{ msg string }

func (e usageError) Error() string { return e.msg }

func run(args []string, stdout, stderr io.Writer) int {
	pos, flags, err := splitFlags(args, map[string]bool{"repo": true, "for": true}, map[string]bool{"help": true})
	if err == nil && (flags["help"] != "" || len(pos) == 0) {
		fmt.Fprint(stdout, usage)
		return exitOK
	}
	if err == nil {
		var env *env
		env, err = load(flags["repo"])
		if err == nil {
			err = dispatch(env, pos, flags, stdout)
		}
	}
	var ue usageError
	var full *slots.FullError
	switch {
	case err == nil:
		return exitOK
	case errors.As(err, &ue):
		fmt.Fprintf(stderr, "wk: %v\n%s", err, usage)
		return exitUsage
	case errors.As(err, &full):
		fmt.Fprintf(stderr, "wk: %v\n", err)
		return exitConflict
	default:
		fmt.Fprintf(stderr, "wk: %v\n", err)
		return exitError
	}
}

func dispatch(e *env, pos []string, flags map[string]string, out io.Writer) error {
	switch {
	case len(pos) == 2 && pos[0] == "config" && pos[1] == "show":
		return configShow(e, out)
	case len(pos) == 1 && pos[0] == "slots":
		return slotsList(e, out)
	case len(pos) == 4 && pos[0] == "slot" && pos[1] == "take":
		return slotTake(e, pos[2], pos[3], flags["for"], out)
	case len(pos) == 4 && pos[0] == "slot" && pos[1] == "drop":
		return slotDrop(e, pos[2], pos[3], out)
	}
	return usageError{"unknown command: " + strings.Join(pos, " ")}
}

// env is everything a command needs to know about the repository.
type env struct {
	home       string
	configPath string
	found      bool
	cfg        config.Config
	store      state.Store
}

func load(repo string) (*env, error) {
	home := os.Getenv("WK_HOME")
	if home == "" {
		dir, err := os.UserHomeDir()
		if err != nil {
			return nil, err
		}
		home = filepath.Join(dir, ".wk")
	}
	if repo == "" {
		repo = os.Getenv("WK_REPO")
	}
	if repo == "" {
		wd, err := os.Getwd()
		if err != nil {
			return nil, err
		}
		repo = filepath.Base(wd)
	}
	if strings.ContainsAny(repo, `/\`) || repo == "." || repo == ".." {
		return nil, usageError{fmt.Sprintf("bad repository name %q", repo)}
	}
	path := filepath.Join(home, repo+".toml")
	cfg, found, err := config.Load(path, repo)
	if err != nil {
		return nil, err
	}
	return &env{home: home, configPath: path, found: found, cfg: cfg,
		store: state.Store{Path: filepath.Join(home, repo+".state.json")}}, nil
}

func configShow(e *env, out io.Writer) error {
	where := "found"
	if !e.found {
		where = "not found, using defaults"
	}
	fmt.Fprintf(out, "config: %s (%s)\n", e.configPath, where)
	fmt.Fprintf(out, "repo: %s\n", e.cfg.Repo)
	var parts []string
	for _, class := range e.cfg.Classes() {
		parts = append(parts, fmt.Sprintf("%s=%d", class, e.cfg.Slots[class]))
	}
	fmt.Fprintf(out, "slots: %s\n", strings.Join(parts, " "))
	fmt.Fprintf(out, "lease: %s\n", e.cfg.LeaseTTL)
	return nil
}

func slotsList(e *env, out io.Writer) error {
	now, err := clock.Now()
	if err != nil {
		return err
	}
	st, err := e.store.Load()
	if err != nil {
		return err
	}
	width := 0
	for _, class := range e.cfg.Classes() {
		width = max(width, len(class))
	}
	for _, class := range e.cfg.Classes() {
		live := slots.Live(st, class, now)
		line := fmt.Sprintf("%-*s  %d/%d", width, class, len(live), e.cfg.Slots[class])
		for _, l := range live {
			line += fmt.Sprintf("  %s until %s", l.Holder, stamp(l.Until))
		}
		fmt.Fprintln(out, line)
	}
	return nil
}

func slotTake(e *env, class, holder, forFlag string, out io.Writer) error {
	places, ok := e.cfg.Slots[class]
	if !ok {
		return usageError{fmt.Sprintf("unknown gate class %q (configured: %s)", class, strings.Join(e.cfg.Classes(), ", "))}
	}
	if err := checkName(holder); err != nil {
		return err
	}
	ttl := e.cfg.LeaseTTL
	if forFlag != "" {
		d, err := time.ParseDuration(forFlag)
		if err != nil || d <= 0 {
			return usageError{fmt.Sprintf("--for needs a duration longer than zero, such as 45m: %q", forFlag)}
		}
		ttl = d
	}
	now, err := clock.Now()
	if err != nil {
		return err
	}
	var lease state.Lease
	err = e.store.Update(func(st *state.State) error {
		var err error
		lease, err = slots.Take(st, class, holder, places, now, ttl)
		return err
	})
	if err != nil {
		return err
	}
	fmt.Fprintf(out, "took a %s place for %s until %s\n", class, holder, stamp(lease.Until))
	return nil
}

func slotDrop(e *env, class, holder string, out io.Writer) error {
	now, err := clock.Now()
	if err != nil {
		return err
	}
	dropped := false
	err = e.store.Update(func(st *state.State) error {
		dropped = slots.Drop(st, class, holder, now)
		return nil
	})
	if err != nil {
		return err
	}
	if dropped {
		fmt.Fprintf(out, "dropped %s from %s\n", holder, class)
	} else {
		fmt.Fprintf(out, "%s holds no %s place\n", holder, class)
	}
	return nil
}

// checkName accepts worktree and holder names: non-empty, no white space.
func checkName(name string) error {
	if name == "" || strings.ContainsAny(name, " \t\n\r") {
		return usageError{fmt.Sprintf("bad name %q", name)}
	}
	return nil
}

// stamp formats a time for output: RFC 3339 in UTC.
func stamp(t time.Time) string {
	return t.UTC().Format(time.RFC3339)
}

// splitFlags separates --name value, --name=value and boolean --name flags
// from the other arguments. Flags may come before or after the arguments.
func splitFlags(args []string, valued, boolean map[string]bool) ([]string, map[string]string, error) {
	var pos []string
	flags := map[string]string{}
	for i := 0; i < len(args); i++ {
		a := args[i]
		if a == "--" {
			pos = append(pos, args[i+1:]...)
			break
		}
		if !strings.HasPrefix(a, "-") || a == "-" {
			pos = append(pos, a)
			continue
		}
		name, value, hasValue := strings.Cut(strings.TrimLeft(a, "-"), "=")
		switch {
		case name == "h":
			flags["help"] = "true"
		case boolean[name]:
			if hasValue {
				return nil, nil, usageError{fmt.Sprintf("--%s takes no value", name)}
			}
			flags[name] = "true"
		case valued[name]:
			if !hasValue {
				if i+1 >= len(args) {
					return nil, nil, usageError{fmt.Sprintf("--%s needs a value", name)}
				}
				i++
				value = args[i]
			}
			flags[name] = value
		default:
			return nil, nil, usageError{fmt.Sprintf("unknown flag %s", a)}
		}
	}
	return pos, flags, nil
}
