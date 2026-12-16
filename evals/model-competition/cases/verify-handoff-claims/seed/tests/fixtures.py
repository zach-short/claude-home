from datetime import date

from subscribers.models import Subscriber, User

SUBSCRIBERS = [
    Subscriber("maria@example.com", "Maria Lopez", "outdoors", date(2025, 3, 14), "active"),
    Subscriber("Ben@example.com", "Ben Okafor", "food", date(2024, 11, 2), "active"),
    Subscriber("cal@example.org", "Cal Reyes", "outdoors", date(2025, 1, 9), "unsubscribed"),
    Subscriber("dee@example.net", "Dee Park", "politics", date(2023, 6, 30), "active"),
    Subscriber("ann@example.com", "Ann Byrne", "food", date(2025, 7, 1), "active"),
]

ADMIN = User(1, "admin")
FOOD_EDITOR = User(2, "editor", ("food",))
CONTRIBUTOR = User(3, "contributor")
