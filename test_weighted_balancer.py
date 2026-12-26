from weighted_balancer import Balancer
b = Balancer({'a': 2, 'b': 1})
assert [b.choose() for _ in range(3)] == ['a', 'a', 'b']
b.health('a', False)
assert b.choose() == 'b'
b.health('b', False)
assert b.choose() is None
print('Balancer tests passed')
