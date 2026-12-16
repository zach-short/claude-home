package state

import (
	"os"
	"path/filepath"
	"strings"
	"sync"
	"testing"
	"time"
)

func TestMissingFileIsEmpty(t *testing.T) {
	st, err := Store{Path: filepath.Join(t.TempDir(), "r.state.json")}.Load()
	if err != nil {
		t.Fatal(err)
	}
	if st.Version != Version || len(st.Slots) != 0 {
		t.Fatalf("unexpected %+v", st)
	}
}

func TestSaveAndLoad(t *testing.T) {
	s := Store{Path: filepath.Join(t.TempDir(), "r.state.json")}
	since := time.Date(2026, 11, 3, 9, 0, 0, 0, time.UTC)
	want := &State{Version: Version, Slots: map[string][]Lease{
		"build": {{Holder: "wk-1", Since: since, Until: since.Add(30 * time.Minute)}},
	}}
	if err := s.Save(want); err != nil {
		t.Fatal(err)
	}
	got, err := s.Load()
	if err != nil {
		t.Fatal(err)
	}
	if len(got.Slots["build"]) != 1 || !got.Slots["build"][0].Until.Equal(since.Add(30*time.Minute)) {
		t.Fatalf("got %+v", got)
	}
}

func TestUpdateIsSerialized(t *testing.T) {
	s := Store{Path: filepath.Join(t.TempDir(), "r.state.json")}
	var wg sync.WaitGroup
	for i := 0; i < 20; i++ {
		wg.Add(1)
		go func() {
			defer wg.Done()
			err := s.Update(func(st *State) error {
				st.Slots["build"] = append(st.Slots["build"], Lease{Holder: "x"})
				return nil
			})
			if err != nil {
				t.Error(err)
			}
		}()
	}
	wg.Wait()
	st, err := s.Load()
	if err != nil {
		t.Fatal(err)
	}
	if n := len(st.Slots["build"]); n != 20 {
		t.Fatalf("lost updates: %d of 20 leases saved", n)
	}
}

func TestNewerVersionIsRejected(t *testing.T) {
	path := filepath.Join(t.TempDir(), "r.state.json")
	if err := os.WriteFile(path, []byte(`{"version": 9, "slots": {}}`), 0o644); err != nil {
		t.Fatal(err)
	}
	_, err := Store{Path: path}.Load()
	if err == nil || !strings.Contains(err.Error(), "newer wk") {
		t.Fatalf("got %v", err)
	}
}
