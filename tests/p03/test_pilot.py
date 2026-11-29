import os
import unittest

from microalbert.p03_isolation import Runner, run

CORPUS = ["mer", "vent", "mer", "soleil", "vent", "mer"]
ALTERNATIVE = "from collections import Counter\ndef frequences(tokens): return dict(Counter(tokens))"
LOOP = "def frequences(tokens):\n d={}\n for t in tokens: d[t]=d.get(t,0)+1\n return d"


class Pilot(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = Runner(os.environ["P03_IMAGE"])

    def test_valid_outputs_and_transfer(self):
        first = run(self.runner, ALTERNATIVE, CORPUS, 0)
        second = run(self.runner, LOOP, CORPUS, 0)
        self.assertEqual(first["observation"], "PASS")
        self.assertEqual(second["observation"], "PASS")
        self.assertEqual(first["distribution"], second["distribution"])
        self.assertNotEqual(first["execution_id"], second["execution_id"])
        transfer = run(self.runner, LOOP, CORPUS, 0, True)
        self.assertEqual(set(transfer["maxima"]), {"nord", "sud"})

    def test_mutation_conserves_total_but_changes_model(self):
        mutant = ALTERNATIVE + """
correct = frequences
def frequences(tokens):
    d = correct(tokens)
    if set(d) == {'mer', 'vent', 'soleil'}:
        d['mer'] -= 1
        d['vent'] += 1
    return d
"""
        report = run(self.runner, mutant, CORPUS, 0)
        self.assertAlmostEqual(sum(report["distribution"].values()), 1)
        self.assertEqual(report["distribution"]["vent"], .5)
        self.assertEqual(run(self.runner, LOOP, CORPUS, 0)["distribution"]["vent"], 1/3)

    def test_logical_and_syntax_failure(self):
        self.assertEqual(run(self.runner, "def frequences(t): return dict.fromkeys(t, 1)",
                             CORPUS, 0)["observation"], "FAIL")
        self.assertEqual(run(self.runner, "def frequences:", CORPUS, 0)["error"], "SyntaxError")

    def test_runtime_restrictions(self):
        source = """
import os, socket
def frequences(tokens):
    assert os.getuid() == 65534
    assert not os.path.exists('/workspace')
    assert not os.path.exists('/var/run/docker.sock')
    assert 'ALBERT_API_KEY' not in os.environ
    try:
        open('/tmp/probe', 'w')
    except OSError:
        pass
    else:
        raise AssertionError()
    assert socket.if_nameindex() == [(1, 'lo')]
    return {word: tokens.count(word) for word in tokens}
"""
        self.assertEqual(run(self.runner, source, CORPUS, 0)["observation"], "PASS")

    def test_timeout_and_output_limit(self):
        with self.assertRaises((OSError, ValueError)):
            run(self.runner, "while True: pass", CORPUS, 0)
        with self.assertRaises(ValueError):
            run(self.runner, "import os\nos.write(1,b'x'*40000)", CORPUS, 0)
