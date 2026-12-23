"""
1. Each train gets the earliest conflict-free path (search over station/time).
2. Simulated annealing finds a better order in which trains claim the track.
Uses only the standard library. Times are whole minutes.
"""
import math
import random
from collections import deque
from dataclasses import dataclass

STATIONS = ["Alpha", "Bravo", "Charlie", "Delta", "Echo"]
DISTANCE_KM = [20, 30, 25, 15]        # between neighbouring stations
LOOPS = [None, 2, 2, 2, None]         # trains each middle station can hold
HEADWAY = 3                           # minimum gap on a track section
DWELL = 2                             # minimum stop at middle stations
HORIZON = 24 * 60


@dataclass(frozen=True)
class Train:
    name: str
    origin: int
    dest: int
    ready: int        # earliest departure, minutes after midnight
    speed: int        # km/h
    priority: int     # higher = delay costs more

    def run_time(self, section):
        return math.ceil(DISTANCE_KM[section] / self.speed * 60)

    def free_running_arrival(self):
        lo, hi = sorted((self.origin, self.dest))
        return self.ready + sum(map(self.run_time, range(lo, hi))) + DWELL * (hi - lo - 1)


class Network:
    def __init__(self):
        self.sections = [[] for _ in DISTANCE_KM]   # (enter, exit)
        self.stations = [[] for _ in STATIONS]      # (arrive, depart)

    def section_free(self, s, start, end):
        return all(end + HEADWAY <= a or start >= b + HEADWAY for a, b in self.sections[s])

    def station_has_room(self, i, start, end):
        if LOOPS[i] is None:                        # terminal yards are unlimited
            return True
        return all(sum(a <= t <= b for a, b in self.stations[i]) < LOOPS[i]
                   for t in range(start, end + 1))

    def find_path(self, train):
        """Breadth-first search for the earliest arrival. State = (station, time)."""
        step = 1 if train.dest > train.origin else -1
        start = (train.origin, train.ready)
        parent, queue, best = {start: None}, deque([start]), None
        while queue:
            node = queue.popleft()
            i, t = node
            if i == train.dest:
                if best is None or t < best[1]:
                    best = node
                continue
            if t >= HORIZON or (best and t >= best[1]):
                continue
            options = []
            # Wait one minute
            if i == train.origin or self.station_has_room(i, t, t + 1):
                options.append(((i, t + 1), ("wait",)))
            # Run to the next station
            j, s = i + step, min(i, i + step)
            arrive = t + train.run_time(s)
            leave = arrive if j == train.dest else arrive + DWELL
            if self.section_free(s, t, arrive) and (
                    j == train.dest or self.station_has_room(j, arrive, leave)):
                options.append(((j, leave), ("run", s, t, arrive)))
            for nxt, action in options:
                if nxt not in parent:
                    parent[nxt] = (node, action)
                    queue.append(nxt)
        if best is None:
            return None
        legs, node = [], best
        while parent[node]:
            node, action = parent[node]
            if action[0] == "run":
                legs.append(action[1:])
        return legs[::-1]                           # [(section, depart, arrive)]

    def reserve(self, train, legs):
        station, arrived = train.origin, None
        for s, dep, arr in legs:
            if arrived is not None:
                self.stations[station].append((arrived, dep))
            self.sections[s].append((dep, arr))
            station, arrived = (s + 1 if station == s else s), arr


def build_schedule(order):
    """Schedule trains in the given order. Returns (weighted delay, paths)."""
    net, paths, cost = Network(), {}, 0
    for train in order:
        legs = net.find_path(train)
        if legs is None:
            return float("inf"), {}
        net.reserve(train, legs)
        paths[train] = legs
        cost += train.priority * (legs[-1][2] - train.free_running_arrival())
    return cost, paths


def optimise(trains, iterations=600, temperature=50.0, seed=1):
    """Simulated annealing over the order in which trains are scheduled."""
    rng = random.Random(seed)
    current = sorted(trains, key=lambda t: (-t.priority, t.ready))
    current_cost, paths = build_schedule(current)
    best_cost, best_paths, first_cost = current_cost, paths, current_cost
    for _ in range(iterations):
        candidate = current[:]
        a, b = rng.sample(range(len(candidate)), 2)
        candidate[a], candidate[b] = candidate[b], candidate[a]
        cost, paths = build_schedule(candidate)
        if cost <= current_cost or rng.random() < math.exp((current_cost - cost) / temperature):
            current, current_cost = candidate, cost
            if cost < best_cost:
                best_cost, best_paths = cost, paths
        temperature = max(temperature * 0.99, 0.5)
    return first_cost, best_cost, best_paths


def clock(minutes):
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def print_timetable(paths):
    for train, legs in sorted(paths.items(), key=lambda p: p[1][0][1]):
        delay = legs[-1][2] - train.free_running_arrival()
        print(f"\n{train.name} (priority {train.priority}, delay {delay} min)")
        here = train.origin
        for s, dep, arr in legs:
            there = s + 1 if here == s else s
            print(f"  {STATIONS[here]:8} {clock(dep)} -> {STATIONS[there]:8} {clock(arr)}")
            here = there


if __name__ == "__main__":
    trains = [
        Train("Express-101",   0, 4, 480, 110, 5),
        Train("Express-102",   4, 0, 485, 110, 5),
        Train("Passenger-201", 0, 4, 470,  70, 3),
        Train("Passenger-202", 4, 0, 475,  70, 3),
        Train("Freight-301",   0, 4, 465,  45, 1),
        Train("Freight-302",   4, 0, 490,  45, 1),
    ]
    first, best, paths = optimise(trains)
    if not paths:
        raise SystemExit("No feasible schedule found within one day.")
    print_timetable(paths)
    print(f"\nWeighted delay: priority-first = {first}, optimised = {best}")
