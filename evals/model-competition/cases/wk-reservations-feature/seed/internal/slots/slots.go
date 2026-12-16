// Package slots is the gate queue: each gate class (build, test, ...) has a
// fixed number of places, and a worktree must hold a place to run that gate.
package slots

import (
	"fmt"
	"strings"
	"time"

	"wk/internal/state"
)

// FullError reports that every place in a class is held.
type FullError struct {
	Class   string
	Places  int
	Holders []string
}

func (e *FullError) Error() string {
	return fmt.Sprintf("%s is full (%d/%d): %s", e.Class, len(e.Holders), e.Places, strings.Join(e.Holders, ", "))
}

// Live returns the leases of class that have not expired at now.
func Live(st *state.State, class string, now time.Time) []state.Lease {
	var live []state.Lease
	for _, l := range st.Slots[class] {
		if now.Before(l.Until) {
			live = append(live, l)
		}
	}
	return live
}

// Prune removes expired leases from every class.
func Prune(st *state.State, now time.Time) {
	for class := range st.Slots {
		live := Live(st, class, now)
		if len(live) == 0 {
			delete(st.Slots, class)
		} else {
			st.Slots[class] = live
		}
	}
}

// Take gives holder a place in class until now+ttl. A holder that already
// has a place gets it renewed.
func Take(st *state.State, class, holder string, places int, now time.Time, ttl time.Duration) (state.Lease, error) {
	Prune(st, now)
	leases := st.Slots[class]
	for i, l := range leases {
		if l.Holder == holder {
			leases[i].Until = now.Add(ttl)
			return leases[i], nil
		}
	}
	if len(leases) >= places {
		holders := make([]string, len(leases))
		for i, l := range leases {
			holders[i] = l.Holder
		}
		return state.Lease{}, &FullError{Class: class, Places: places, Holders: holders}
	}
	lease := state.Lease{Holder: holder, Since: now, Until: now.Add(ttl)}
	st.Slots[class] = append(leases, lease)
	return lease, nil
}

// Drop gives back holder's place in class. It reports whether there was one.
func Drop(st *state.State, class, holder string, now time.Time) bool {
	Prune(st, now)
	leases := st.Slots[class]
	for i, l := range leases {
		if l.Holder == holder {
			st.Slots[class] = append(leases[:i], leases[i+1:]...)
			if len(st.Slots[class]) == 0 {
				delete(st.Slots, class)
			}
			return true
		}
	}
	return false
}
