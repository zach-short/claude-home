package config

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
	"time"
)

func TestParseFullConfig(t *testing.T) {
	src := `# wk config for kessik
repo = "kessik"   # name used in messages

[slots]
build = 2
test = 1

[leases]
default = "45m"
`
	cfg, err := Parse(strings.NewReader(src), "fallback")
	if err != nil {
		t.Fatal(err)
	}
	if cfg.Repo != "kessik" || cfg.Slots["build"] != 2 || cfg.Slots["test"] != 1 || len(cfg.Slots) != 2 {
		t.Fatalf("unexpected config %+v", cfg)
	}
	if cfg.LeaseTTL != 45*time.Minute {
		t.Fatalf("lease ttl %v", cfg.LeaseTTL)
	}
}

func TestMissingFileGivesDefaults(t *testing.T) {
	cfg, found, err := Load(filepath.Join(t.TempDir(), "none.toml"), "wk")
	if err != nil || found {
		t.Fatalf("found=%v err=%v", found, err)
	}
	if cfg.Repo != "wk" || cfg.LeaseTTL != 30*time.Minute || cfg.Slots["build"] != 1 {
		t.Fatalf("unexpected defaults %+v", cfg)
	}
}

func TestErrorsNameTheLine(t *testing.T) {
	cases := map[string]string{
		"[slots]\nbuild = 0\n":        "line 2",
		"[cache]\nsize = 3\n":         "unknown section",
		"colour = \"blue\"\n":         "unknown key colour",
		"[leases]\ndefault = \"x\"\n": "line 2",
		"[leases]\ndefault = 45\n":    "quoted duration",
	}
	for src, want := range cases {
		_, err := Parse(strings.NewReader(src), "r")
		if err == nil || !strings.Contains(err.Error(), want) {
			t.Errorf("%q: got %v, want error containing %q", src, err, want)
		}
	}
}

func TestLoadReadsFile(t *testing.T) {
	path := filepath.Join(t.TempDir(), "kessik.toml")
	if err := os.WriteFile(path, []byte("[slots]\ndeploy = 1\n"), 0o644); err != nil {
		t.Fatal(err)
	}
	cfg, found, err := Load(path, "kessik")
	if err != nil || !found {
		t.Fatalf("found=%v err=%v", found, err)
	}
	if got := cfg.Classes(); len(got) != 1 || got[0] != "deploy" {
		t.Fatalf("classes %v", got)
	}
}
