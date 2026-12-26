class Balancer:

    def __init__(self, weights):
        self.weights = weights
        self.healthy = set(weights)
        self.index = 0

    def choose(self):
        schedule = [n for n, w in self.weights.items() if n in self.healthy for _ in range(w)]
        if not schedule:
            return None
        n = schedule[self.index % len(schedule)]
        self.index += 1
        return n

    def health(self, name, ok):
        if ok:
            self.healthy.add(name)
        else:
            self.healthy.discard(name)
if __name__ == '__main__':
    b = Balancer({'api-a': 2, 'api-b': 1})
    print([b.choose() for _ in range(9)])
