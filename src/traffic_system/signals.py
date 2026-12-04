class SignalController:
    PHASES = (
        ("north_south_green", 30),
        ("north_south_yellow", 5),
        ("east_west_green", 30),
        ("east_west_yellow", 5),
    )

    def __init__(self):
        self.phase_index = 0
        self.remaining_seconds = self.PHASES[0][1]

    @property
    def current_phase(self):
        return self.PHASES[self.phase_index][0]

    def advance_time(self, seconds=1):
        if seconds <= 0:
            raise ValueError("Time must be positive.")

        while seconds > 0:
            if seconds < self.remaining_seconds:
                self.remaining_seconds -= seconds
                seconds = 0
            else:
                seconds -= self.remaining_seconds
                self.phase_index = (
                    self.phase_index + 1
                ) % len(self.PHASES)

                self.remaining_seconds = self.PHASES[
                    self.phase_index
                ][1]
