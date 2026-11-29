def verifier(f):
    assert f(2) == [[True, False], [True, True]]
    for size in (1, 4):
        rows = f(size)
        assert len(rows) == size
        for index, row in enumerate(rows):
            assert len(row) == size
            assert all(type(flag) is bool for flag in row)
            assert row == [True] * (index + 1) + [False] * (size - index - 1)
    rows = f(3)
    rows[0][0] = False
    assert rows[1][0] is True
    for invalid in (0, -1, True, 2.0):
        try:
            f(invalid)
        except ValueError:
            continue
        raise AssertionError("ValueError attendue pour une taille invalide")
