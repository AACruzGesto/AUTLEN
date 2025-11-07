"""
    Equipo docente de Autómatas y Lenguajes Curso 2025-26
    Última modificación: 18 de septiembre de 2025
"""

from automaton import FiniteAutomaton

def _re_to_rpn(re_string):
    """
    Convert re to reverse polish notation (RPN).

    Does not check that the input re is syntactically correct.

    Args:
        re_string: Regular expression in infix notation. Type: str

    Returns:
        Regular expression in reverse polish notation. Type: str

    """
    stack = [] # List of strings
    rpn_string = ""
    for x in re_string:
        if x == "+":
            while len(stack) > 0 and stack[-1] != "(":
                rpn_string += stack.pop()
            stack.append(x)
        elif x == ".":
            while len(stack) > 0 and stack[-1] == ".":
                rpn_string += stack.pop()
            stack.append(x)
        elif x == "(":
            stack.append(x)
        elif x == ")":
            while stack[-1] != "(":
                rpn_string += stack.pop()
            stack.pop()
        else:
            rpn_string += x

    while len(stack) > 0:
        rpn_string += stack.pop()

    return rpn_string



class REParser():
    """Class for processing regular expressions in Kleene's syntax."""
    
    def __init__(self) -> None:
        self.state_counter = 0

    def _new_state(self):
        """
        Crea un nombre de estado nuevo único.
        En vez de inventar nombres a mano, decimos:
        q0, q1, q2, ...
        """
        name = f"q{self.state_counter}"
        self.state_counter +=1
        return name

    # ==========================================================
    #  1. AUTÓMATA DEL LENGUAJE VACÍO
    # ==========================================================
    def _create_automaton_empty(self):
        """
        Create an automaton that accepts the empty language.

        Returns:
            Automaton that accepts the empty language. Type: FiniteAutomaton

        Lenguaje vacío = NO acepta ninguna cadena.
        Autómata típico:
            (q0)  <-- inicial
            q0 NO es final
            sin transiciones
        """
        q0 = self._new_state()
        return FiniteAutomaton(
            initial_state = q0,
            states = [q0],
            symbols = (),
            transitions = {},
            final_states = set(),
        )     
        
    # ==========================================================
    #  2. AUTÓMATA QUE ACEPTA λ
    # ==========================================================
    def _create_automaton_lambda(self):
        
        """
        Create an automaton that accepts the empty string.

        Returns:
            Automaton that accepts the empty string. Type: FiniteAutomaton

        Lenguaje {λ} = acepta SOLO la cadena vacía.
        Autómata típico:
            (q0) y q0 es FINAL
            sin transiciones
        """
        #---------------------------------------------------------------------
        q0 = self._new_state()
        return FiniteAutomaton(initial_state = q0, states = [q0], symbols = (),
                                transitions = {}, final_states= {q0})
       
        #---------------------------------------------------------------------


    def _create_automaton_symbol(self, symbol):
        """
        Create an automaton that accepts one symbol.

        Args:
            symbol: Symbol that the automaton should accept. Type: str

        Returns:
            Automaton that accepts a symbol. Type: FiniteAutomaton

        Crea un AFD mínimo que acepta JUSTO ese símbolo.
        Por ejemplo, para "a":

            q0 --a--> q1
            q0 inicial, q1 final
        """
        q0 = self._new_state()
        q1 = self._new_state()
        auto = FiniteAutomaton(initial_state=q0,states=[q0,q1],symbols=(symbol,),
                               transitions={},final_states={q1},)
        auto.add_transition(q0, symbol,q1)
        return auto


    def _create_automaton_star(self, automaton):
        """
        Create an automaton that accepts the Kleene star of another.

        Args:
            automaton: Automaton whose Kleene star must be computed. Type: FiniteAutomaton

        Returns:
            Automaton that accepts the Kleene star. Type: FiniteAutomaton

        Recibe un autómata A y devuelve A*
        Es el esquema de Thompson:

            nuevo_ini --λ--> A.ini
            nuevo_ini --λ--> nuevo_fin
            (cada fin de A) --λ--> A.ini
            (cada fin de A) --λ--> nuevo_fin

        Con esto aceptas: λ, una vez A, dos veces A, tres veces A...
        """
        #---------------------------------------------------------------------
        new_ini = self._new_state()
        new_fin = self._new_state()

        res = FiniteAutomaton(initial_state=new_ini,states= list(automaton.states)+
                              [new_ini,new_fin],symbols=tuple(automaton.symbols),
                              transitions = {},final_states= {new_fin},)
        
        for s in automaton.states:
            for sym, dests in automaton.transitions[s].items():
                for d in dests:
                    res.add_transition(s,sym,d)
        
        res.add_transition(new_ini, None, new_fin)
        res.add_transition(new_ini, None, automaton.initial_state)
        
        for f in automaton.final_states:
            res.add_transition(f, None, new_fin)
            res.add_transition(f, None, automaton.initial_state) 

        return res


    def _create_automaton_union(self, automaton1, automaton2):
        """
        Create an automaton that accepts the union of two automata.

        Args:
            automaton1: First automaton of the union. Type: FiniteAutomaton.
            automaton2: Second automaton of the union. Type: FiniteAutomaton.

        Returns:
            Automaton that accepts the union. Type: FiniteAutomaton.

        """
        #---------------------------------------------------------------------
        new_ini = self._new_state()
        new_fin = self._new_state()

        res = FiniteAutomaton(initial_state=new_ini,states=
                               list(automaton1.states) + list(automaton2.states) 
                              +[new_ini, new_fin],symbols= tuple(sorted(set(automaton1.symbols) | 
                              set(automaton2.symbols))), transitions={},final_states= {new_fin})

        for s in automaton1.states:
            for sym, dests in automaton1.transitions[s].items():
                for d in dests:
                    res.add_transition(s,sym,d)

        for s in automaton2.states:
            for sym, dests in automaton2.transitions[s].items():
                for d in dests:
                    res.add_transition(s,sym,d)

        res.add_transition(new_ini, None, automaton1.initial_state)
        res.add_transition(new_ini, None, automaton2.initial_state)

        for f in automaton1.final_states:
            res.add_transition(f, None, new_fin)

        for f in automaton2.final_states:
            res.add_transition(f, None, new_fin)
        return res
        #---------------------------------------------------------------------


    def _create_automaton_concat(self, automaton1, automaton2):
        """
        Create an automaton that accepts the concatenation of two automata.

        Args:
            automaton1: First automaton of the concatenation. Type: FiniteAutomaton.
            automaton2: Second automaton of the concatenation. Type: FiniteAutomaton.

        Returns:
            Automaton that accepts the concatenation. Type: FiniteAutomaton.

        """
    #---------------------------------------------------------------------
        res = FiniteAutomaton(
        initial_state=automaton1.initial_state,
        states=list(automaton1.states) + list(automaton2.states),
        symbols=tuple(sorted(set(automaton1.symbols) | set(automaton2.symbols))),
        transitions={},
        final_states=set(automaton2.final_states),)

        for s in automaton1.states:
            for sym, dests in automaton1.transitions[s].items():
                for d in dests:
                    res.add_transition(s,sym,d)

        for s in automaton2.states:
            for sym, dests in automaton2.transitions[s].items():
                for d in dests:
                    res.add_transition(s,sym,d)

        for f in automaton1.final_states:
            res.add_transition(f, None, automaton2.initial_state)
        
        return res
    #---------------------------------------------------------------------


    def create_automaton(
        self,
        re_string,
    ):
        """
        Create an automaton from a regex.

        Args:
            re_string: String with the regular expression in Kleene notation. Type: str

        Returns:
            Automaton equivalent to the regex. Type: FiniteAutomaton

        """
        if not re_string:
            return self._create_automaton_empty()
        
        rpn_string = _re_to_rpn(re_string)

        stack = [] # list of FiniteAutomatons

        self.state_counter = 0
        for x in rpn_string:
            if x == "*":
                aut = stack.pop()
                stack.append(self._create_automaton_star(aut))
            elif x == "+":
                aut2 = stack.pop()
                aut1 = stack.pop()
                stack.append(self._create_automaton_union(aut1, aut2))
            elif x == ".":
                aut2 = stack.pop()
                aut1 = stack.pop()
                stack.append(self._create_automaton_concat(aut1, aut2))
            elif x == "λ":
                stack.append(self._create_automaton_lambda())
            else:
                stack.append(self._create_automaton_symbol(x))

        return stack.pop()
