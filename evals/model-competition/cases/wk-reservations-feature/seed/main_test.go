package main

import (
	"bytes"
	"os"
	"path/filepath"
	"strings"
	"testing"
)

// wk runs one command in a fresh WK_HOME with a fixed clock.
func wk(t *testing.T, home string, args ...string) (int, string, string) {
	t.Helper()
	t.Setenv("WK_HOME", home)
	t.Setenv("WK_REPO", "kessik")
	if os.Getenv("WK_NOW") == "" {
		t.Setenv("WK_NOW", "2026-11-03T09:00:00Z")
	}
	var out, errOut bytes.Buffer
	code := run(args, &out, &errOut)
	return code, out.String(), errOut.String()
}

func writeConfig(t *testing.T, home, text string) {
	t.Helper()
	if err := os.WriteFile(filepath.Join(home, "kessik.toml"), []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
}

func TestConfigShow(t *testing.T) {
	home := t.TempDir()
	writeConfig(t, home, "[slots]\nbuild = 2\ntest = 1\n[leases]\ndefault = \"45m\"\n")
	code, out, _ := wk(t, home, "config", "show")
	want := "config: " + filepath.Join(home, "kessik.toml") + " (found)\nrepo: kessik\nslots: build=2 test=1\nlease: 45m0s\n"
	if code != 0 || out != want {
		t.Fatalf("code %d\n got: %q\nwant: %q", code, out, want)
	}
}

func TestSlotTakeFullAndDrop(t *testing.T) {
	home := t.TempDir()
	writeConfig(t, home, "[slots]\nbuild = 1\n")
	if code, out, _ := wk(t, home, "slot", "take", "build", "wk-1", "--for", "20m"); code != 0 ||
		out != "took a build place for wk-1 until 2026-11-03T09:20:00Z\n" {
		t.Fatalf("take: %d %q", code, out)
	}
	if code, _, errOut := wk(t, home, "slot", "take", "build", "wk-2"); code != 3 || !strings.Contains(errOut, "build is full (1/1): wk-1") {
		t.Fatalf("second take: %d %q", code, errOut)
	}
	if code, out, _ := wk(t, home, "slots"); code != 0 || out != "build  1/1  wk-1 until 2026-11-03T09:20:00Z\n" {
		t.Fatalf("slots: %d %q", code, out)
	}
	if code, out, _ := wk(t, home, "slot", "drop", "build", "wk-1"); code != 0 || out != "dropped wk-1 from build\n" {
		t.Fatalf("drop: %d %q", code, out)
	}
}

func TestUsageErrors(t *testing.T) {
	home := t.TempDir()
	for _, args := range [][]string{{"frobnicate"}, {"slot", "take", "nosuch", "wk-1"}, {"slots", "--colour"}} {
		if code, _, _ := wk(t, home, args...); code != 2 {
			t.Errorf("%v: exit %d, want 2", args, code)
		}
	}
}
