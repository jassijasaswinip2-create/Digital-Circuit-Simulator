from flask import Flask, render_template, request
import os
import imageio
from graphviz import Digraph

app = Flask(__name__)

# Directory to save FSM diagrams
DIAGRAM_PATH = "static/diagrams"
os.makedirs(DIAGRAM_PATH, exist_ok=True)


# -------------------------------
# FSM Class for Digital Circuits
# -------------------------------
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
        self.history.clear()
        for symbol in input_sequence:
            self.step(symbol)
        return self.history

    def get_transition_table(self):
        return [(s, i, nxt) for (s, i), nxt in self.transition_func.items()]

    def generate_graphviz_diagram(self, use_svg=True):
        fmt = "svg" if use_svg else "png"
        dot = Digraph(name=self.name, format=fmt)
        dot.attr(rankdir="LR", size="6,4", dpi="300")
        dot.attr("node", shape="circle", style="filled", fontname="Arial", fontsize="14")

        for state in self.states:
            color = "orange" if state == self.current_state else "lightblue"
            dot.node(state, state, fillcolor=color)

        for (s, i), nxt in self.transition_func.items():
            label = f"In={i}"
            dot.edge(s, nxt, label=label)

        output_path = os.path.join(DIAGRAM_PATH, f"{self.name}_diagram")
        dot.render(output_path, cleanup=True)
        return output_path + f".{fmt}"

    def generate_animation(self):
        frames = []
        for idx, (s, i, n) in enumerate(self.history):
            dot = Digraph(name=f"{self.name}_frame_{idx}", format="png")
            dot.attr(rankdir="LR", size="6,4", dpi="200")
            dot.attr("node", shape="circle", style="filled", fontname="Arial", fontsize="12")

            for state in self.states:
                fill = "orange" if state == s else ("lightgreen" if state == n else "lightblue")
                dot.node(state, state, fillcolor=fill)

            for (src, inp), dst in self.transition_func.items():
                color = "red" if (src, inp, dst) == (s, i, n) else "black"
                penwidth = "2" if color == "red" else "1"
                dot.edge(src, dst, label=f"In={inp}", color=color, penwidth=penwidth)

            frame_path = os.path.join(DIAGRAM_PATH, f"frame_{idx}")
            dot.render(frame_path, cleanup=True)
            frames.append(imageio.v2.imread(frame_path + ".png"))

        gif_path = os.path.join(DIAGRAM_PATH, f"{self.name}_animation.gif")
        imageio.mimsave(gif_path, frames, duration=1)
        return gif_path


# -------------------------------
# Predefined Circuits
# -------------------------------
def get_circuit(choice, initial_state="0"):
    if choice == "D Flip-Flop":
        transitions = {
            ("0", "0"): "0", ("0", "1"): "1",
            ("1", "0"): "0", ("1", "1"): "1"
        }
        return DigitalCircuitFSM(["0", "1"], ["0", "1"], transitions, initial_state, "D Flip-Flop")

    elif choice == "T Flip-Flop":
        transitions = {
            ("0", "0"): "0", ("0", "1"): "1",
            ("1", "0"): "1", ("1", "1"): "0"
        }
        return DigitalCircuitFSM(["0", "1"], ["0", "1"], transitions, initial_state, "T Flip-Flop")

    return None


# -------------------------------
# Flask Routes
# -------------------------------
@app.route("/", methods=["GET", "POST"])
def index():
    circuits = ["D Flip-Flop", "T Flip-Flop"]

    if request.method == "POST":
        circuit_choice = request.form.get("circuit")
        initial_state = request.form.get("state")
        input_sequence = [x.strip() for x in request.form.get("inputs").split(",") if x.strip()]

        fsm = get_circuit(circuit_choice, initial_state)
        if not fsm:
            return render_template("index.html", circuits=circuits, error="Invalid circuit selected.")

        history = fsm.simulate(input_sequence)
        table = fsm.get_transition_table()
        gif_path = fsm.generate_animation()
        diagram_path = fsm.generate_graphviz_diagram(use_svg=True)

        return render_template(
            "index.html",
            circuits=circuits,
            selected_circuit=circuit_choice,
            state=initial_state,
            inputs=input_sequence,
            history=history,
            table=table,
            gif_path=gif_path,
            diagram_path=diagram_path
        )

    return render_template("index.html", circuits=circuits)


if __name__ == "__main__":
    app.run(debug=True)
