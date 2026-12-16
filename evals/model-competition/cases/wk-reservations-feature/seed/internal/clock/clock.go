// Package clock gives the current time. Tests and scripted runs set WK_NOW to
// an RFC 3339 time to make every command use that instant instead.
package clock

import (
	"fmt"
	"os"
	"time"
)

// Now returns the current time in UTC, or the time in WK_NOW when it is set.
func Now() (time.Time, error) {
	v := os.Getenv("WK_NOW")
	if v == "" {
		return time.Now().UTC(), nil
	}
	t, err := time.Parse(time.RFC3339, v)
	if err != nil {
		return time.Time{}, fmt.Errorf("WK_NOW: %w", err)
	}
	return t.UTC(), nil
}
