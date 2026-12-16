// Package state stores what wk knows between commands in one JSON file per
// repository, <WK_HOME>/<repo>.state.json.
//
// Many agent sessions run wk at the same time. Every change goes through
// Store.Update, which holds an exclusive lock on <state file>.lock while it
// reads, changes and writes the file. Writes go to a temporary file that is
// renamed over the old one, so a reader never sees half a file.
package state

import (
	"encoding/json"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"syscall"
	"time"
)

// Version is the state format this wk writes. Files without a version are
// read as version 1.
const Version = 1

// Lease is one place in a gate class, held by a worktree until it expires.
type Lease struct {
	Holder string    `json:"holder"`
	Since  time.Time `json:"since"`
	Until  time.Time `json:"until"`
}

// State is the content of the state file.
type State struct {
	Version int                `json:"version"`
	Slots   map[string][]Lease `json:"slots"`
}

// Store reads and writes one state file.
type Store struct {
	Path string
}

// Load reads the state. A missing file gives an empty state.
func (s Store) Load() (*State, error) {
	data, err := os.ReadFile(s.Path)
	if errors.Is(err, os.ErrNotExist) {
		return &State{Version: Version, Slots: map[string][]Lease{}}, nil
	}
	if err != nil {
		return nil, err
	}
	var st State
	if err := json.Unmarshal(data, &st); err != nil {
		return nil, fmt.Errorf("state file %s: %w", s.Path, err)
	}
	if st.Version > Version {
		return nil, fmt.Errorf("state file %s was written by a newer wk (version %d)", s.Path, st.Version)
	}
	if st.Version == 0 {
		st.Version = Version
	}
	if st.Slots == nil {
		st.Slots = map[string][]Lease{}
	}
	return &st, nil
}

// Save writes the state atomically. It does not lock; use Update to change state.
func (s Store) Save(st *State) error {
	if err := os.MkdirAll(filepath.Dir(s.Path), 0o755); err != nil {
		return err
	}
	data, err := json.MarshalIndent(st, "", "  ")
	if err != nil {
		return err
	}
	tmp, err := os.CreateTemp(filepath.Dir(s.Path), filepath.Base(s.Path)+".*.tmp")
	if err != nil {
		return err
	}
	defer os.Remove(tmp.Name())
	if _, err := tmp.Write(append(data, '\n')); err != nil {
		tmp.Close()
		return err
	}
	if err := tmp.Sync(); err != nil {
		tmp.Close()
		return err
	}
	if err := tmp.Close(); err != nil {
		return err
	}
	return os.Rename(tmp.Name(), s.Path)
}

// Update locks the state file, applies fn and saves the result. When fn
// returns an error nothing is written and the error is returned.
func (s Store) Update(fn func(*State) error) error {
	if err := os.MkdirAll(filepath.Dir(s.Path), 0o755); err != nil {
		return err
	}
	lock, err := os.OpenFile(s.Path+".lock", os.O_CREATE|os.O_RDWR, 0o644)
	if err != nil {
		return err
	}
	defer lock.Close()
	if err := syscall.Flock(int(lock.Fd()), syscall.LOCK_EX); err != nil {
		return fmt.Errorf("lock %s: %w", lock.Name(), err)
	}
	defer syscall.Flock(int(lock.Fd()), syscall.LOCK_UN)
	st, err := s.Load()
	if err != nil {
		return err
	}
	if err := fn(st); err != nil {
		return err
	}
	st.Version = Version
	return s.Save(st)
}
