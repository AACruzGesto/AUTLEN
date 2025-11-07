"""
    Equipo docente de Autómatas y Lenguajes Curso 2025-26
    Última modificación: 18 de septiembre de 2025
"""

from collections import deque
from graphviz import Digraph
from utils import is_deterministic

"""
    Podéis implementar cualquier función auxiliar que consideréis necesaria
"""
"""
Esta clase representa un AFND con transiciones lamda:
    states: conjunto de estados ({"q0","q1",...}).
    symbols: alfabeto visible ({"a","b",...}); λ no va aquí.
    transitions: diccionario anidado transitions[estado][símbolo] -> {destinos}. Para λ se usa symbol = None.
    initial_state: estado inicial (string).
    final_states: conjunto de estados de aceptación.
"""

class FiniteAutomaton:

    def epsilon_closure(self,state_set):
            stack = list(state_set)
            closure = set(state_set)
            while stack:
                st = stack.pop()
                for sym, dests in self.transitions.get(st,{}).items():
                    if sym is None:
                        for d in dests:
                            if d not in closure:
                                closure.add(d)
                                stack.append(d)
            return closure

    def __init__(self, initial_state, states, symbols, transitions, final_states):

        self.initial_state = initial_state
        self.states = set(states or [])
        self.symbols = set(symbols or [])

        self.transitions = {}
        if transitions:
            for s, m in transitions.items():
                self.transitions.setdefault(s, {})
                for sym, dests in m.items():
                    self.transitions[s][sym] = set(dests)

        for s in self.states:
            self.transitions.setdefault(s, {})

        self.final_states = set(final_states or [])
    
    def add_transition(self,start_state, symbol, end_state):

        # Aseguramos que los estados existen
        if start_state not in self.states:
            self.states.add(start_state)
            self.transitions.setdefault(start_state, {}) 
        if end_state not in self.states:
            self.states.add(end_state)
            self.transitions.setdefault(end_state, {})
        
        # Aseguramos el diccionario de transiciones
        if start_state not in self.transitions:
            self.transitions[start_state] = {}
        if symbol not in self.transitions[start_state]:
            self.transitions[start_state][symbol] = set()

        # Añade una flecha desde start_state con symbol hacia end_state
        self.transitions[start_state][symbol].add(end_state)

        # Si el símbolo no está lo añadimos
        if symbol is not None and symbol not in self.symbols:
            self.symbols.add(symbol)
        pass

    # ----------------------------------------------------------
    # Aceptación de cadenas en AFnD con λ
    # ----------------------------------------------------------

    def _epsilon_closure(self, state_set):
        """Devuelve el cierre-ε de state_set (λ representado como None)."""
        stack = list(state_set)
        closure = set(state_set)
        while stack:
            st = stack.pop()
            for sym, dests in self.transitions.get(st, {}).items():
                if sym is None:
                    for d in dests:
                        if d not in closure:
                            closure.add(d)
                            stack.append(d)
        return closure

    def _move(self, state_set, symbol):
        """Union de destinos con 'symbol' desde cualquiera en state_set (sin λ)."""
        out = set()
        for st in state_set:
            out |= self.transitions.get(st, {}).get(symbol, set())
        return out

    # ----------------------------------------------------------
    # Aceptación de cadenas en AFnD con λ
    # ----------------------------------------------------------
    def accepts(self, cadena):
        current = self._epsilon_closure({self.initial_state})

        for ch in cadena:
            # 1) moverse con el símbolo
            U = self._move(current, ch)
            # 2) aplicar cierre-ε a todos los destinos
            current = self._epsilon_closure(U)
            if not current:
                break

        return any(st in self.final_states for st in current)

    def to_deterministic(self):
        """
        Convierte este AFND con λ (symbol=None) en un AFD total (sin λ)
        mediante construcción por subconjuntos con cierre-ε.
        """
        def name_of(subset):
            if not subset:
                return "∅"
            return "{" + ";".join(sorted(subset)) + "}"

        sigma = sorted(s for s in self.symbols if s is not None)
        start_subset = frozenset(self._epsilon_closure({self.initial_state}))

        subset_to_name = {start_subset: name_of(start_subset)}
        dfa_states_queue = [start_subset]
        dfa_finals = set()

        dfa = FiniteAutomaton(
            initial_state=subset_to_name[start_subset],
            states=[subset_to_name[start_subset]],
            symbols=tuple(sigma),
            transitions={},
            final_states=set(),
        )

        if set(start_subset) & self.final_states:
            dfa_finals.add(subset_to_name[start_subset])

        sink_name = "⊥"
        sink_created = False

        def ensure_sink():
            nonlocal sink_created
            if not sink_created:
                dfa.states.add(sink_name)
                for a in sigma:
                    dfa.add_transition(sink_name, a, sink_name)
                sink_created = True

        while dfa_states_queue:
            S = dfa_states_queue.pop()
            S_name = subset_to_name[S]
            for a in sigma:
                U = self._move(S, a)                    
                T = frozenset(self._epsilon_closure(U))  
                if not T:
                    ensure_sink()
                    dfa.add_transition(S_name, a, sink_name)
                    continue
                if T not in subset_to_name:
                    T_name = name_of(T)
                    subset_to_name[T] = T_name
                    dfa_states_queue.append(T)
                    dfa.states.add(T_name)
                    if set(T) & self.final_states:
                        dfa_finals.add(T_name)
                dfa.add_transition(S_name, a, subset_to_name[T])

        for q in list(dfa.states):
            for a in sigma:
                if a not in dfa.transitions.get(q, {}):
                    ensure_sink()
                    dfa.add_transition(q, a, sink_name)

        dfa.final_states = dfa_finals
        return dfa



    def to_minimized(self):
        """
        Devuelve un DFA mínimo equivalente.
        1) Convierte el autómata actual en DFA total (sin λ) con to_deterministic()
        2) Elimina inalcanzables
        3) Hopcroft (refinamiento de particiones) para minimizar
        """
        dfa = self.to_deterministic()
        sigma = sorted(s for s in dfa.symbols if s is not None) 

        def reachable_from(start):
            seen, stack = set([start]), [start]
            while stack:
                q = stack.pop()
                for a in sigma:
                    for d in dfa.transitions.get(q, {}).get(a, set()):
                        if d not in seen:
                            seen.add(d)
                            stack.append(d)
            return seen

        reachable = reachable_from(dfa.initial_state)
        Q = set(reachable)
        F = set(q for q in dfa.final_states if q in Q)

        delta = {}
        for q in Q:
            delta[q] = {}
            for a in sigma:
                dests = dfa.transitions.get(q, {}).get(a, set())
                rep = next(iter(dests)) if dests else None
                delta[q][a] = rep

        nonF = Q - F
        P = [F] if F else []
        if nonF:
            P.append(nonF)
        W = [F] if F else []
        if nonF and (not F or len(nonF) < len(F)):
            W = [nonF]

        def predecessors(A, a):
            target = set()
            Aset = set(A)
            for q in Q:
                if delta[q][a] in Aset:
                    target.add(q)
            return target

        while W:
            A = W.pop()
            for a in sigma:
                X = predecessors(A, a)
                if not X:
                    continue
                newP = []
                for Y in P:
                    inter = Y & X
                    diff  = Y - X
                    if inter and diff:
                        newP.append(inter)
                        newP.append(diff)
                        if Y in W:
                            W.remove(Y)
                            W.append(inter)
                            W.append(diff)
                        else:
                            W.append(inter if len(inter) <= len(diff) else diff)
                    else:
                        newP.append(Y)
                P = newP

        def block_name(block):
            return "[" + ",".join(sorted(block)) + "]"

        state_to_block = {}
        for block in P:
            for q in block:
                state_to_block[q] = block

        min_states = [block_name(B) for B in P]
        min_initial = block_name(state_to_block[dfa.initial_state])
        min_finals = {block_name(B) for B in P if (B & F)}

        min_dfa = FiniteAutomaton(
            initial_state=min_initial,
            states=min_states,
            symbols=tuple(sigma),
            transitions={},
            final_states=min_finals,
        )

        for B in P:
            rep = next(iter(B))
            from_name = block_name(B)
            for a in sigma:
                to_state = delta[rep][a]
                to_block = state_to_block[to_state]
                to_name = block_name(to_block)
                min_dfa.add_transition(from_name, a, to_name)

        return min_dfa

    def draw(self, path="./images/", filename="automata.png", view=False):
        dot = Digraph(comment="Automata", format="png")
        dot.attr(rankdir="LR")

        dot.node("", shape="none")

        for state in self.states:
            if state in self.final_states:
                dot.node(state, shape="doublecircle")
            else:
                dot.node(state, shape="circle")
        
        dot.edge("", self.initial_state)

        for state_ini in self.transitions:
            for symbol in self.transitions[state_ini]:
                for state_fin in self.transitions[state_ini][symbol]:
                    dot.edge(state_ini, state_fin, symbol if symbol is not None else "λ")

        dot.render(path+filename, view=view)
