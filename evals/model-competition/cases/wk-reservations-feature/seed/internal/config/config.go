// Package config reads a repository's wk config file, <WK_HOME>/<repo>.toml.
//
// The format is a small subset of TOML: comments start with #, a line
// [name] starts a section, and every other line is key = value, where the
// value is a quoted string or a whole number.
//
//	repo = "kessik"
//
//	[slots]
//	build = 2
//	test = 1
//
//	[leases]
//	default = "45m"
package config

import (
	"bufio"
	"errors"
	"fmt"
	"io"
	"os"
	"sort"
	"strconv"
	"strings"
	"time"
)

// Config is the effective configuration of one repository.
type Config struct {
	Repo     string
	Slots    map[string]int // places per gate class
	LeaseTTL time.Duration  // how long a slot place lasts unless renewed
}

// Default is the configuration used when a repository has no config file.
func Default(repo string) Config {
	return Config{
		Repo:     repo,
		Slots:    map[string]int{"build": 1, "test": 1},
		LeaseTTL: 30 * time.Minute,
	}
}

// Load reads path. A missing file gives the default configuration and found=false.
func Load(path, repo string) (cfg Config, found bool, err error) {
	f, err := os.Open(path)
	if errors.Is(err, os.ErrNotExist) {
		return Default(repo), false, nil
	}
	if err != nil {
		return Config{}, false, err
	}
	defer f.Close()
	cfg, err = Parse(f, repo)
	return cfg, true, err
}

// Parse reads a config file. Keys that are not set keep their defaults.
func Parse(r io.Reader, repo string) (Config, error) {
	cfg := Default(repo)
	slotsSet := false
	section := ""
	sc := bufio.NewScanner(r)
	for n := 1; sc.Scan(); n++ {
		line := strings.TrimSpace(stripComment(sc.Text()))
		if line == "" {
			continue
		}
		if strings.HasPrefix(line, "[") {
			if !strings.HasSuffix(line, "]") {
				return Config{}, fmt.Errorf("config line %d: bad section header %q", n, line)
			}
			section = strings.TrimSpace(line[1 : len(line)-1])
			switch section {
			case "slots", "leases":
			default:
				return Config{}, fmt.Errorf("config line %d: unknown section [%s]", n, section)
			}
			continue
		}
		key, raw, ok := strings.Cut(line, "=")
		if !ok {
			return Config{}, fmt.Errorf("config line %d: expected key = value", n)
		}
		key, raw = strings.TrimSpace(key), strings.TrimSpace(raw)
		val, err := parseValue(raw)
		if err != nil {
			return Config{}, fmt.Errorf("config line %d: %v", n, err)
		}
		switch {
		case section == "" && key == "repo":
			s, ok := val.(string)
			if !ok || s == "" {
				return Config{}, fmt.Errorf("config line %d: repo must be a non-empty string", n)
			}
			cfg.Repo = s
		case section == "slots":
			places, ok := val.(int)
			if !ok || places < 1 {
				return Config{}, fmt.Errorf("config line %d: slots.%s must be a whole number of at least 1", n, key)
			}
			if !slotsSet {
				cfg.Slots = map[string]int{}
				slotsSet = true
			}
			cfg.Slots[key] = places
		case section == "leases" && key == "default":
			d, err := parseDuration(val)
			if err != nil {
				return Config{}, fmt.Errorf("config line %d: leases.default: %v", n, err)
			}
			cfg.LeaseTTL = d
		default:
			name := key
			if section != "" {
				name = section + "." + key
			}
			return Config{}, fmt.Errorf("config line %d: unknown key %s", n, name)
		}
	}
	if err := sc.Err(); err != nil {
		return Config{}, err
	}
	return cfg, nil
}

// Classes returns the gate classes in name order.
func (c Config) Classes() []string {
	names := make([]string, 0, len(c.Slots))
	for name := range c.Slots {
		names = append(names, name)
	}
	sort.Strings(names)
	return names
}

func parseDuration(val any) (time.Duration, error) {
	s, ok := val.(string)
	if !ok {
		return 0, fmt.Errorf("must be a quoted duration such as \"45m\"")
	}
	d, err := time.ParseDuration(s)
	if err != nil {
		return 0, err
	}
	if d <= 0 {
		return 0, fmt.Errorf("must be longer than zero")
	}
	return d, nil
}

func parseValue(raw string) (any, error) {
	if strings.HasPrefix(raw, `"`) {
		s, err := strconv.Unquote(raw)
		if err != nil {
			return nil, fmt.Errorf("bad string %s", raw)
		}
		return s, nil
	}
	n, err := strconv.Atoi(raw)
	if err != nil {
		return nil, fmt.Errorf("value %q is not a quoted string or a whole number", raw)
	}
	return n, nil
}

func stripComment(line string) string {
	inString := false
	for i, r := range line {
		switch {
		case r == '"' && (i == 0 || line[i-1] != '\\'):
			inString = !inString
		case r == '#' && !inString:
			return line[:i]
		}
	}
	return line
}
