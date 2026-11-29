def verifier(f):
    tokens = ["NSI", "Python", "NSI"]
    for values, expected in (([], {}), (tokens, {"NSI": 2, "Python": 1}),
                             (["", "é", "", "é", ""], {"": 3, "é": 2})):
        original = values[:]
        result = f(values)
        assert type(result) is dict and result == expected
        assert all(type(count) is int for count in result.values())
        assert values == original
