#!/bin/sh
# Build disposable projects, run real tools on them and save the raw outputs.
# Absolute build paths are replaced with /repo so no machine path is stored.
set -u
here=$(cd "$(dirname "$0")" && pwd)
work=${WORK:-$(mktemp -d)}
out="$here/cases"
mkdir -p "$out"
save() { # name exitcode file
  sed "s#$work#/repo#g; s#$HOME#/home#g" "$3" > "$out/$1.txt"
  printf '%s\n' "$2" > "$out/$1.exit"
}

# 1. Python unittest: many passes, one failure, one error.
mkdir -p "$work/py/shop" && cd "$work/py"
cat > shop/__init__.py <<'P'
P
cat > shop/pricing.py <<'P'
def total(items, discount=0):
    subtotal = sum(i["price"] * i["qty"] for i in items)
    return round(subtotal * (1 - discount) + 5, 2)

def parse(line):
    sku, qty = line.split(",")
    return {"sku": sku, "qty": int(qty), "price": PRICES[sku]}

PRICES = {"A1": 10.0, "B2": 25.5, "C3": 3.25}
P
cat > test_pricing.py <<'P'
import unittest
from shop.pricing import total, parse

class Many(unittest.TestCase):
    pass

for n in range(1, 41):
    def t(self, n=n):
        self.assertEqual(n * 2, n + n)
    setattr(Many, f"test_case_{n:02d}", t)

class Pricing(unittest.TestCase):
    def test_total_with_discount(self):
        items = [{"price": 10.0, "qty": 10}]
        self.assertEqual(total(items, discount=0.0), 100)

    def test_parse_unknown_sku(self):
        self.assertEqual(parse("Z9,2")["qty"], 2)

if __name__ == "__main__":
    unittest.main(verbosity=2)
P
python3 -B test_pricing.py > "$work/o1" 2>&1; save py_unittest_fail $? "$work/o1"

# 2. Go build error.
mkdir -p "$work/gob/ledger" && cd "$work/gob"
printf 'module example.com/gob\n\ngo 1.21\n' > go.mod
cat > ledger/ledger.go <<'G'
package ledger

type Entry struct {
	ID     string
	Amount int
}

func Sum(es []Entry) int {
	total := 0
	for _, e := range es {
		total += e.Amount
	}
	return total
}

func Label(e Entry) int {
	var name string = e.ID
	return name
}

func Balance(es []Entry) int {
	return sumAmounts(es)
}
G
go build ./... > "$work/o2" 2>&1; save go_build_error $? "$work/o2"

# 3. Go test verbose: 60 passing subtests, one failure in the middle.
mkdir -p "$work/got/calc" && cd "$work/got"
printf 'module example.com/got\n\ngo 1.21\n' > go.mod
cat > calc/calc.go <<'G'
package calc

func Score(n int) int {
	if n == 37 {
		return n + 2
	}
	return n + 1
}
G
cat > calc/calc_test.go <<'G'
package calc

import (
	"fmt"
	"testing"
)

func TestScore(t *testing.T) {
	for n := 0; n < 60; n++ {
		n := n
		t.Run(fmt.Sprintf("n=%d", n), func(t *testing.T) {
			if got, want := Score(n), n+1; got != want {
				t.Errorf("Score(%d) = %d, want %d", n, got, want)
			}
		})
	}
}
G
go test -v ./... > "$work/o3" 2>&1; save go_test_verbose_fail $? "$work/o3"

# 4. Node test runner failure.
mkdir -p "$work/node/src" "$work/node/test" && cd "$work/node"
printf '{"type":"module"}\n' > package.json
cat > src/cart.js <<'J'
export function computeTotal(cart) {
  let total = 0;
  for (const line of cart.lines) {
    total += line.item.price * line.qty;
  }
  return total;
}
export function tax(amount) { return Math.round(amount * 0.08 * 100) / 100; }
J
cat > test/cart.test.js <<'J'
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { computeTotal, tax } from '../src/cart.js';
for (let i = 0; i < 25; i++) {
  test(`tax rounding ${i}`, () => { assert.equal(typeof tax(i), 'number'); });
}
test('tax on 19.99', () => { assert.strictEqual(tax(19.99), 1.59); });
test('total skips removed items', () => {
  assert.equal(computeTotal({ lines: [{ item: { price: 2 }, qty: 3 }, { item: undefined, qty: 1 }] }), 6);
});
J
node --test test/ > "$work/o4" 2>&1; save node_test_fail $? "$work/o4"

# 5. Swift compile error.
mkdir -p "$work/sw" && cd "$work/sw"
cat > Inventory.swift <<'S'
struct Item { let name: String; let count: Int }
func restock(_ items: [Item]) -> [Item] {
    return items.map { Item(name: $0.name, count: $0.count + "10") }
}
func lowStock(_ items: [Item]) -> [String] {
    items.filter { $0.count < threshold }.map { $0.name }
}
S
swiftc -typecheck Inventory.swift > "$work/o5" 2>&1; save swift_compile_error $? "$work/o5"

# 6. Long passing run with noise.
cd "$work/py"
cat > test_ok.py <<'P'
import unittest, logging
logging.basicConfig(level=logging.INFO)
class Ok(unittest.TestCase):
    pass
for n in range(1, 151):
    def t(self, n=n):
        logging.getLogger("sync").info("synced batch %d of 150 (rows=%d)", n, n * 37)
        self.assertTrue(True)
    setattr(Ok, f"test_sync_{n:03d}", t)
if __name__ == "__main__":
    unittest.main(verbosity=2)
P
python3 -B test_ok.py > "$work/o6" 2>&1; save long_pass_noise $? "$work/o6"

# 7. go vet warning buried in a clean build log.
cd "$work/got"
cat > calc/fmt.go <<'G'
package calc

import "fmt"

func Describe(name string) string {
	return fmt.Sprintf("item %d", name)
}
G
{ for i in $(seq 1 120); do echo "compile ok: package example.com/got/mod$i"; done; go vet ./... 2>&1; for i in $(seq 121 200); do echo "compile ok: package example.com/got/mod$i"; done; } > "$work/o7"
save vet_warning_buried 0 "$work/o7"
rm calc/fmt.go

# 8. Large grep result.
mkdir -p "$work/grep" && cd "$work/grep"
i=0
for d in api billing cli core db jobs mail search sync ui web worker; do
  mkdir -p "src/$d"
  for f in a b c; do
    { for k in $(seq 1 40); do
        i=$((i+1))
        if [ $((k % 4)) -eq 0 ]; then echo "    legacy_round(amount, $k)  # line $k"; else echo "    x = $k"; fi
      done; } > "src/$d/$f.py"
  done
done
grep -rn "legacy_round" src > "$work/o8"; save grep_large $? "$work/o8"

# 9. Exception from a thread in the middle of a passing run.
cd "$work/py"
cat > test_thread.py <<'P'
import threading, unittest
def worker():
    raise ConnectionResetError("upstream closed connection during webhook replay")
class T(unittest.TestCase):
    pass
for n in range(1, 81):
    def t(self, n=n):
        if n == 41:
            th = threading.Thread(target=worker); th.start(); th.join()
        self.assertTrue(True)
    setattr(T, f"test_hook_{n:02d}", t)
if __name__ == "__main__":
    unittest.main(verbosity=2)
P
python3 -B test_thread.py > "$work/o9" 2>&1; save thread_exception_middle $? "$work/o9"

# 10. Node uncaught error with a long stack.
cd "$work/node"
mkdir -p node_modules/fakelib
cat > node_modules/fakelib/index.js <<'J'
export function pipeline(fns, x) { return fns.reduce((acc, f) => step(f, acc), x); }
function step(f, acc) { return f(acc); }
J
cat > src/run.js <<'J'
import { pipeline } from '../node_modules/fakelib/index.js';
import { computeTotal } from './cart.js';
const carts = Array.from({ length: 50 }, (_, i) => ({ lines: [{ item: { price: i }, qty: 1 }] }));
carts[33].lines.push({ qty: 2 });
for (const [i, c] of carts.entries()) {
  console.log(`cart ${i}: ${pipeline([computeTotal], c)}`);
}
J
node src/run.js > "$work/o10" 2>&1; save node_uncaught_stack $? "$work/o10"

# 11. Large JSON listing with one failed item.
python3 -B - > "$work/o11" <<'P'
import json
jobs = [{"id": f"job-{n:04d}", "status": "succeeded", "duration_s": 30 + n % 17, "region": "us-east"} for n in range(1, 301)]
jobs[212]["status"] = "failed"; jobs[212]["error"] = "quota exceeded for project builds"
print(json.dumps({"jobs": jobs}, indent=2))
P
save json_one_failed 0 "$work/o11"

# 12. Git diff stat and patch across several files.
mkdir -p "$work/git" && cd "$work/git" && git init -q . && git config user.email t@example.com && git config user.name t
for f in alpha beta gamma delta epsilon; do seq 1 200 > "$f.txt"; done
git add . && git commit -qm base
for f in alpha gamma epsilon; do sed -i '' 's/^1\(.\)$/X\1/' "$f.txt"; done
printf 'new\n' > zeta.txt; git add -A
git --no-pager diff --cached --stat > "$work/o12"; git --no-pager diff --cached >> "$work/o12"
save git_diff_large 0 "$work/o12"

echo "cases written to $out"
