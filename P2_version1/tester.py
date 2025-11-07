# test_all.py
"""
Pruebas integradas para:
- REParser.create_automaton (ER -> AFND con λ)
- FiniteAutomaton.accepts
- FiniteAutomaton.to_deterministic (AFNDλ -> DFA total)
- FiniteAutomaton.to_minimized (Hopcroft)
Opcional: dibujar autómatas (Graphviz).
"""

import unittest
from re_parser import REParser
from automaton import FiniteAutomaton


# --------- utilidades de apoyo ---------

def sample_accepts_equal(auto1, auto2, samples):
    """Comprueba que ambos autómatas dan el mismo resultado de aceptación
    sobre una lista de cadenas 'samples'."""
    for s in samples:
        if auto1.accepts(s) != auto2.accepts(s):
            return False
    return True


def all_transitions_total(dfa):
    """Devuelve True si el DFA está total:
    - No hay λ en symbols
    - Para cada estado y cada símbolo hay exactamente 1 destino
    """
    if any(s is None for s in dfa.symbols):
        return False
    for q in dfa.states:
        for a in dfa.symbols:
            dests = dfa.transitions.get(q, {}).get(a, set())
            if len(dests) != 1:
                return False
    return True


# --------- pruebas del parser/accepts ---------

class TestREParser(unittest.TestCase):
    """Tests para el parser de ER y aceptación."""

    def _create_evaluator(self, regex):
        return REParser().create_automaton(regex)

    def _check(self, evaluator, string, should_accept=True):
        with self.subTest(string=string):
            self.assertEqual(evaluator.accepts(string), should_accept)

    def test_fixed(self):
        eva = self._create_evaluator("H.e.l.l.o")
        # eva.draw(filename="test_fixed", view=False)
        self._check(eva, "Hello", True)
        self._check(eva, "Helloo", False)
        self._check(eva, "Hell", False)
        self._check(eva, "llH", False)
        self._check(eva, "", False)

    def test_star(self):
        eva = self._create_evaluator("a*.b*")
        # eva.draw(filename="test_star", view=False)
        for s in ["", "a", "b", "aa", "bb", "ab", "aab", "abb"]:
            self._check(eva, s, True)
        for s in ["ba", "aba", "bab"]:
            self._check(eva, s, False)

    def test_or_star(self):
        eva = self._create_evaluator("(a+b)*")
        # eva.draw(filename="test_or", view=False)
        for s in ["", "a", "b", "aa", "bb", "ab", "ba", "aab", "abb", "aba", "bab"]:
            self._check(eva, s, True)

    def test_number(self):
        num = "(0+1+2+3+4+5+6+7+8+9)"
        eva = self._create_evaluator(f"({num}.{num}*.,.{num}*)+{num}*")
        # eva.draw(filename="test_number", view=False)
        self._check(eva, ",", False)
        self._check(eva, "1,7", True)
        self._check(eva, "25,73", True)
        self._check(eva, "5027", True)
        self._check(eva, ",13", False)
        self._check(eva, "13,", True)
        self._check(eva, "3,7,12", False)

    def test_lambda_and_empty(self):
        """Comprueba {λ} y ∅ desde helpers del parser."""
        # {λ}
        eva_lambda = REParser()._create_automaton_lambda()
        self.assertTrue(eva_lambda.accepts(""))
        self.assertFalse(eva_lambda.accepts("a"))
        # ∅
        eva_empty = REParser()._create_automaton_empty()
        self.assertFalse(eva_empty.accepts(""))
        self.assertFalse(eva_empty.accepts("a"))


# --------- pruebas de determinización ---------

class TestDeterminization(unittest.TestCase):
    """Pruebas para AFNDλ -> DFA total."""

    def test_determinize_equivalence_and_total(self):
        # AFNDλ para (a+b)* . a  (todas las cadenas que terminan en 'a')
        q0, q1, q2 = "q0", "q1", "q2"
        afnd = FiniteAutomaton(
            initial_state=q0,
            states=[q0, q1, q2],
            symbols=("a", "b"),
            transitions={
                q0: {"a": {q0}, "b": {q0}, None: {q1}},  # bucles a/b y λ -> q1
                q1: {"a": {q2}},                         # forzamos última 'a'
                q2: {}
            },
            final_states={q2},
        )

        dfa = afnd.to_deterministic()

        # 1) Equivalencia sobre un muestreo amplio
        samples = ["", "a", "b", "ab", "ba", "bb", "aaa", "aab", "bba", "abbba", "bbb"]
        self.assertTrue(sample_accepts_equal(afnd, dfa, samples))

        # 2) Debe ser total
        self.assertTrue(all_transitions_total(dfa))


# --------- pruebas de minimización ---------

class TestMinimization(unittest.TestCase):
    """Pruebas para minimización (Hopcroft) sobre DFA total."""

    def test_minimize_keeps_language_and_reduces(self):
        # DFA redundante que acepta 'múltiplos de 2' en binario (terminan en 0)
        # Construimos con estados equivalentes a propósito:
        s0, s1, s2 = "S0", "S1", "S2"     # S1 y S2 serán equivalentes
        dfa = FiniteAutomaton(
            initial_state=s0,
            states=[s0, s1, s2],
            symbols=("0", "1"),
            transitions={
                s0: {"0": {s1}, "1": {s2}},
                s1: {"0": {s1}, "1": {s2}},  # acepta (termina en 0)
                s2: {"0": {s1}, "1": {s2}},
            },
            final_states={s1},
        )
        # totalízalo por si tu constructor no lo estuviera (debería estarlo ya)
        dfa_total = dfa.to_deterministic()
        dfa_min = dfa_total.to_minimized()

        # Lenguaje igual en un muestreo
        samples = ["", "0", "1", "10", "11", "101", "1010", "1110", "1111", "000"]
        self.assertTrue(sample_accepts_equal(dfa_total, dfa_min, samples))

        # Debe reducir (al menos no crecer)
        self.assertLessEqual(len(dfa_min.states), len(dfa_total.states))

        # Y seguir siendo total
        self.assertTrue(all_transitions_total(dfa_min))


# --------- smoke test integrado: ER -> AFND -> DFA -> DFAmin ---------

class TestEndToEnd(unittest.TestCase):
    def test_pipeline(self):
        # ER: (a+b)* . a
        eva = REParser().create_automaton("(a+b)*.a")
        dfa = eva.to_deterministic()
        dfa_min = dfa.to_minimized()

        # Mismo lenguaje en muestreo
        samples = ["", "a", "b", "ab", "ba", "aa", "bb", "abb", "bbbba"]
        self.assertTrue(sample_accepts_equal(eva, dfa_min, samples))

        # Totalidad asegurada en dfa y dfa_min
        self.assertTrue(all_transitions_total(dfa))
        self.assertTrue(all_transitions_total(dfa_min))


if __name__ == "__main__":
    unittest.main()
