from flask import Flask, render_template, request
import os
import imageio.v2 as imageio
from graphviz import Digraph

app = Flask(__name__)
DIAGRAM_PATH = "static/diagrams"
os.makedirs(DIAGRAM_PATH, exist_ok=True)

# ------------------------------
# FSM Simulator
# ------------------------------
class DigitalCircuitFSM:
    def __init__(self, states, inputs, transition_func, initial_state, name="Circuit"):
        self.states = states
        self.inputs = inputs
        self.transition_func = transition_func
        self.current_state = initial_state
        self.name = name
        self.history = []

    def step(self, input_symbol):
        key = (self.current_state, input_symbol)
        if key not in self.transition_func:
            return None
        next_state = self.transition_func[key]
        self.history.append((self.current_state, input_symbol, next_state))
        self.current_state = next_state
        return next_state

    def simulate(self, input_sequence):
        self.history = []
        for symbol in input_sequence:
            if symbol not in self.inputs:
                raise ValueError(f"Invalid input '{symbol}' for {self.name}")
            self.step(symbol)
        return self.history

    def get_transition_table(self):
        return [(s, i, nxt) for (s, i), nxt in self.transition_func.items()]

    def generate_gif(self):
        if not self.history:
            return None
        frames = []
        for idx, (s, i, n) in enumerate(self.history):
            dot = Digraph(format='png')
            for state in self.states:
                if state == n:
                    dot.node(state, style='filled', color='green')
                elif state == s:
                    dot.node(state, style='filled', color='orange')
                else:
                    dot.node(state)
            for (cur, inp), nxt in self.transition_func.items():
                dot.edge(cur, nxt, label=f"{inp}")
            tmp_file = os.path.join(DIAGRAM_PATH, f"frame_{idx}.png")
            dot.render(tmp_file, cleanup=True)
            frames.append(imageio.imread(tmp_file + ".png"))
            os.remove(tmp_file + ".png")
        gif_path = os.path.join(DIAGRAM_PATH, f"{self.name}_animation.gif")
        imageio.mimsave(gif_path, frames, fps=1)
        return gif_path

# ------------------------------
# Circuits
# ------------------------------
def get_circuit(choice, initial_state='0'):
    if choice == 'D Flip-Flop':
        transitions = {('0','0'):'0',('0','1'):'1',('1','0'):'0',('1','1'):'1'}
        return DigitalCircuitFSM(['0','1'], ['0','1'], transitions, initial_state, "D Flip-Flop")
    elif choice == 'T Flip-Flop':
        transitions = {('0','0'):'0',('0','1'):'1',('1','0'):'1',('1','1'):'0'}
        return DigitalCircuitFSM(['0','1'], ['0','1'], transitions, initial_state, "T Flip-Flop")
    elif choice == 'SR Flip-Flop':
        transitions = {('0','00'):'0',('1','00'):'1',('0','10'):'1',('1','10'):'1',('0','01'):'0',('1','01'):'0'}
        return DigitalCircuitFSM(['0','1'], ['00','01','10'], transitions, initial_state, "SR Flip-Flop")
    return None
@app.route("/", methods=["GET", "POST"])
def index():
    error_message = None
    if request.method == "POST":
        circuit_choice = request.form.get("circuit")
        initial_state = request.form.get("state")
        input_sequence = [x.strip() for x in request.form.get("inputs").split(',')]
        try:
            fsm = get_circuit(circuit_choice, initial_state)
            history = fsm.simulate(input_sequence)
            table = fsm.get_transition_table()
            gif_path = fsm.generate_gif()
            return render_template("index.html",
                                   circuits=["D Flip-Flop","T Flip-Flop","SR Flip-Flop"],
                                   selected_circuit=circuit_choice,
                                   state=initial_state,
                                   inputs=input_sequence,
                                   history=history,
                                   table=table,
                                   gif_path=gif_path,
                                   error_message=None)
        except ValueError as ve:
            error_message = str(ve)
    return render_template("index.html", circuits=["D Flip-Flop","T Flip-Flop","SR Flip-Flop"], error_message=error_message)

if __name__ == "__main__":
    app.run(debug=True)
