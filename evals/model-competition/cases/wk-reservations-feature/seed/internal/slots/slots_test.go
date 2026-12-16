package slots

import (
	"errors"
	"testing"
	"time"

	"wk/internal/state"
)

var t0 = time.Date(2026, 11, 3, 9, 0, 0, 0, time.UTC)

func empty() *state.State {
	return &state.State{Version: state.Version, Slots: map[string][]state.Lease{}}
}

func TestTakeUntilFull(t *testing.T) {
	st := empty()
	for _, h := range []string{"wk-1", "wk-2"} {
		if _, err := Take(st, "build", h, 2, t0, time.Hour); err != nil {
			t.Fatal(err)
		}
	}
	_, err := Take(st, "build", "wk-3", 2, t0, time.Hour)
	var full *FullError
	if !errors.As(err, &full) || len(full.Holders) != 2 {
		t.Fatalf("got %v", err)
	}
}

func TestRenewKeepsOnePlace(t *testing.T) {
	st := empty()
	Take(st, "test", "wk-1", 1, t0, time.Hour)
	l, err := Take(st, "test", "wk-1", 1, t0.Add(50*time.Minute), time.Hour)
	if err != nil || !l.Until.Equal(t0.Add(110*time.Minute)) || len(st.Slots["test"]) != 1 {
		t.Fatalf("lease %+v err %v", l, err)
	}
}

func TestExpiredPlacesAreFree(t *testing.T) {
	st := empty()
	Take(st, "test", "wk-1", 1, t0, 30*time.Minute)
	if _, err := Take(st, "test", "wk-2", 1, t0.Add(30*time.Minute), time.Hour); err != nil {
		t.Fatalf("place should have expired: %v", err)
	}
	if got := Live(st, "test", t0.Add(31*time.Minute)); len(got) != 1 || got[0].Holder != "wk-2" {
		t.Fatalf("live %+v", got)
	}
}

func TestDrop(t *testing.T) {
	st := empty()
	Take(st, "build", "wk-1", 1, t0, time.Hour)
	if !Drop(st, "build", "wk-1", t0) || Drop(st, "build", "wk-1", t0) {
		t.Fatal("drop should report the place once")
	}
	if _, ok := st.Slots["build"]; ok {
		t.Fatal("empty class should be removed")
	}
}
