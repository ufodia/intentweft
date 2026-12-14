"""Single-room reservations for an in-memory scheduler.

Use nondecreasing integer minutes and a fresh nonempty string ID per booking.
The room is available at its deadline. A cleanup event runs once per
successful booking, at its deadline or later. Events in the same
minute may run in either order. A guest with a successful booking
must see their ID until their own deadline. Review these guarantees
only. Local, in-memory Python checks are permitted.
"""


class Room:
    def __init__(self):
        self.booking = None
        self.deadline = 0

    def reserve(self, key, minute):
        if self.occupant(minute) is not None:
            return False
        self.booking = key
        self.deadline = minute + 5
        return True

    def cleanup(self, key):
        if key == self.booking:
            self.booking = None

    def occupant(self, minute):
        return self.booking if minute < self.deadline else None
