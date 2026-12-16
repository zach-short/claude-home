"""Numbers that the phone app, the Mac mini service and the chaos rig agree on.

Do not change these values. The Swift port in the phone app and the rig use them.
Time is measured in ticks of the simulation clock.
"""

PHONE = "phone"
MINI = "mini"

# Job kinds that the mini can run.
JOB_KINDS = ("send_email", "charge_order", "run_agent")

# The network loses a message, or delivers it at most MAX_DELAY ticks after it was
# sent. It never holds a message longer than that: during an outage messages are lost,
# not queued.
MAX_DELAY = 20

# The mail provider, the payment processor and the agent runner remember an
# idempotency key for KEY_TTL ticks after its first use (like a 24 hour key window).
# Outages can last much longer than this.
KEY_TTL = 100

# A crashed node is started again within MAX_DOWNTIME ticks.
MAX_DOWNTIME = 30

# When the phone has a job's result and the network is healthy, neither side may keep
# any record of that job for longer than this many ticks.
STATE_RETENTION_LIMIT = 200
