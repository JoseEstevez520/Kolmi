import { mergeStatement, hasStatementRef, DEFAULT_PREFS } from './explore.js'

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms))

const json = (value) => JSON.stringify(value)

export const FIXTURE_REGIONS = [
  { id: 'molecules', title: 'Molecules', icon: 'flask' },
  { id: 'cells', title: 'Cells', icon: 'layers' },
  { id: 'circuits', title: 'Circuits', icon: 'network' },
  { id: 'brain', title: 'Brain', icon: 'brain' },
  { id: 'behaviour', title: 'Behaviour', icon: 'repeat' },
  { id: 'disease', title: 'Disease', icon: 'bug' },
]

const DIAGRAM_SVG = "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 640 220' role='img'><rect width='640' height='220' rx='16' fill='var(--color-bg-subtle)'/><rect x='40' y='70' width='150' height='80' rx='12' fill='var(--color-bg-muted)' stroke='var(--color-border-strong)'/><text x='115' y='115' text-anchor='middle' font-family='Inter,sans-serif' font-size='15' fill='var(--color-fg)'>Axon terminal</text><line x1='200' y1='110' x2='270' y2='110' stroke='var(--color-fg-muted)' stroke-width='3'/><polygon points='270,102 286,110 270,118' fill='var(--color-fg-muted)'/><text x='235' y='95' text-anchor='middle' font-family='Inter,sans-serif' font-size='12' fill='var(--color-fg-secondary)'>releases</text><circle cx='320' cy='110' r='14' fill='#EFA220' opacity='0.25'/><circle cx='320' cy='110' r='5' fill='#EFA220'/><circle cx='356' cy='94' r='4' fill='#EFA220'/><circle cx='366' cy='126' r='4' fill='#EFA220'/><rect x='420' y='70' width='180' height='80' rx='12' fill='var(--color-bg-muted)' stroke='var(--color-border-strong)'/><text x='510' y='115' text-anchor='middle' font-family='Inter,sans-serif' font-size='15' fill='var(--color-fg)'>Postsynaptic cell</text></svg>"

const DIAGRAM_BRIEF = "Draw an axon terminal on the left, an arrow labelled releases, neurotransmitter dots in the cleft and a postsynaptic membrane on the right."

const sourceNeuroscience = `root = Page([lead, cards, sketch, fig, scale, areas, closing])

lead = Text("The nervous system is a network of cells that carries signals through the body. A [synapse](concept:synapse) lets one neuron pass a signal to the next, and whole [circuits](concept:circuits) turn those signals into [behaviour](concept:behaviour).")

cards = Cards([neuronCard])
neuronCard = Card("How a neuron works", "Dendrites receive signals, the cell body sums them and the axon carries the impulse on.", "https://commons.wikimedia.org/wiki/File:Blausen_0657_MultipolarNeuron.png", "https://thumb.wikimedia.org/wikipedia/commons/thumb/1/10/Blausen_0657_MultipolarNeuron.png/960px-Blausen_0657_MultipolarNeuron.png")

sketch = Diagram("How a signal crosses a synapse", ${json(DIAGRAM_BRIEF)})

fig = Figure("Signals travel from molecules to cells, through circuits, into the brain and out as behaviour.", [molecules, arrow1, cells, arrow2, circuits, arrow3, brain, arrow4, behaviour], "row")
molecules = Area("Molecules", [dopamine, glutamate], "blue", "flask", "Neurotransmitters and channels.")
dopamine = Chip("Dopamine", "blue")
glutamate = Chip("Glutamate", "blue")
arrow1 = Arrow("bind")
cells = Area("Cells", [neuron, glia], "violet", "layers", "Neurons and supporting cells.")
neuron = Chip("Neuron", "violet")
glia = Chip("Glia", "violet")
arrow2 = Arrow("connect")
circuits = Area("Circuits", [synapse, plasticity], "teal", "network", "Circuits repeat and change.")
synapse = Chip("Synapse", "teal")
plasticity = Chip("Plasticity", "teal")
arrow3 = Arrow("shape")
brain = Area("Brain", [hippocampus, cortex], "amber", "brain", "Regions and networks.")
hippocampus = Chip("Hippocampus", "amber")
cortex = Chip("Cortex", "amber")
arrow4 = Arrow("drive")
behaviour = Chip("Memory and action", "green")

scale = Table(["Level", "Typical scale", "What changes"], [["Molecules", "nanometres", "Channels open and close"], ["Cells", "micrometres", "Action potentials travel"], ["Circuits", "millimetres", "Synapses strengthen"], ["Brain", "centimetres", "Regions cooperate"], ["Behaviour", "seconds to years", "Learning and habits"]])

areas = DescriptionList([dNeuron, dSynapse, dDopamine, dMemory])
dNeuron = DescriptionItem("Neuron", "A cell that carries electrical signals from its dendrites, along its axon, to its terminals.")
dSynapse = DescriptionItem("Synapse", "The junction where one neuron releases a neurotransmitter onto the next one.")
dDopamine = DescriptionItem("Dopamine", "A neurotransmitter tied to movement, motivation and reward learning.")
dMemory = DescriptionItem("Memory", "The lasting change in circuits that lets experience shape what comes next.")

closing = Callout("note", "Every level studies the same event at a different scale: a signal crossing a synapse can be described as a molecule, a cell, a circuit or a behaviour.")`

const sourceNeuroscienceDrawn = sourceNeuroscience.replace(
  `sketch = Diagram("How a signal crosses a synapse", ${json(DIAGRAM_BRIEF)})`,
  `sketch = Diagram("How a signal crosses a synapse", ${json(DIAGRAM_BRIEF)}, "A signal crosses the synapse", ${json(DIAGRAM_SVG)})`,
)

const sourceNeuron = `root = Page([lead, anatomy, parts, table, note])

lead = Text("A **neuron** is an excitable cell built to carry information. Dendrites collect inputs, the cell body integrates them, and the axon sends an output to other cells.")

anatomy = Figure("A neuron collects signals at its dendrites, sums them in the cell body and sends an action potential down the axon.", [inputs, arrow1, soma, arrow2, axon, arrow3, terminals], "row")
inputs = Group([d1, d2, d3], "column")
d1 = Chip("Dendrite", "violet")
d2 = Chip("Dendrite", "violet")
d3 = Chip("Synapse", "teal")
arrow1 = Arrow("sums")
soma = Area("Cell body", [nucleus], "blue", "cpu", "Where graded potentials meet.")
nucleus = Chip("Nucleus", "blue")
arrow2 = Arrow("fires")
axon = Area("Axon", [myelin, hillock], "amber", "zap", "Carries the action potential.")
myelin = Chip("Myelin", "amber", "layers", "insulates")
hillock = Chip("Axon hillock", "amber")
arrow3 = Arrow("releases")
terminals = Chip("Terminals", "teal")

parts = DescriptionList([d1, d2, d3, d4])
d1 = DescriptionItem("Dendrites", "Branching receivers that turn synaptic inputs into graded electrical changes.")
d2 = DescriptionItem("Soma", "The cell body that sums inputs and decides whether to fire.")
d3 = DescriptionItem("Axon", "The long fiber that carries an action potential away from the cell body.")
d4 = DescriptionItem("Myelin", "A fatty sheath made by glia that speeds up the signal along the axon.")

table = Table(["Part", "Role", "Signal"], [["Dendrite", "Receives input", "Graded"], ["Axon hillock", "Decides to fire", "Threshold"], ["Axon", "Carries output", "Action potential"], ["Terminal", "Releases transmitter", "Chemical"]])

note = Callout("tip", "The action potential is all-or-nothing: once the axon hillock crosses threshold, the signal travels to the terminals at full strength.")`

const sourceSynapse = `root = Page([lead, figure, steps, note])

lead = Text("A **synapse** is the narrow gap where one neuron passes a signal to the next. The electrical signal becomes a chemical one and then turns back into an electrical signal.")

figure = Figure("An action potential opens calcium channels, vesicles release neurotransmitter into the cleft, and receptors on the next neuron respond.", [presynaptic, arrow1, cleft, arrow2, postsynaptic], "row")
presynaptic = Area("Presynaptic terminal", [vesicles, ca], "violet", "zap", "Arrival of the action potential.")
vesicles = Chip("Synaptic vesicle", "violet")
ca = Chip("Calcium channel", "blue")
arrow1 = Arrow("releases")
cleft = Chip("Neurotransmitter", "teal", "flask", "in the cleft")
arrow2 = Arrow("binds")
postsynaptic = Area("Postsynaptic membrane", [receptor, channel], "amber", "key", "Receptors open channels.")
receptor = Chip("Receptor", "amber")
channel = Chip("Ion channel", "blue")

steps = Table(["Step", "What happens", "Result"], [["1", "Action potential reaches the terminal", "Voltage-gated calcium channels open"], ["2", "Calcium enters the terminal", "Vesicles fuse with the membrane"], ["3", "Neurotransmitter crosses the cleft", "It binds receptors on the next cell"], ["4", "Receptors open ion channels", "The postsynaptic cell changes its voltage"]])

note = Callout("note", "A synapse can strengthen or weaken with use. That change is one of the cellular foundations of learning and memory.")`

const sourceDopamine = `root = Page([lead, pathway, roles, table, note])

lead = Text("**Dopamine** is a neurotransmitter made in a few small groups of neurons. It travels through long pathways to the striatum, cortex and other regions, shaping movement, motivation and learning.")

pathway = Figure("Dopamine neurons in the midbrain project to the striatum and cortex, where release changes movement and reward learning.", [source, arrow1, target1, arrow2, target2], "column")
source = Area("Midbrain", [vta, snc], "blue", "brain", "Dopamine neurons originate here.")
vta = Chip("VTA", "blue")
snc = Chip("Substantia nigra", "blue")
arrow1 = Arrow("projects to")
target1 = Area("Striatum", [motor, habit], "teal", "repeat", "Movement and habits.")
motor = Chip("Movement", "teal")
habit = Chip("Habit learning", "teal")
arrow2 = Arrow("projects to")
target2 = Area("Cortex", [motivation, reward], "amber", "lightbulb", "Motivation and prediction.")
motivation = Chip("Motivation", "amber")
reward = Chip("Reward error", "amber")

roles = DescriptionList([d1, d2, d3])
d1 = DescriptionItem("Movement", "Dopamine in the striatum helps start and smooth movement; its loss underlies Parkinson's disease.")
d2 = DescriptionItem("Motivation", "Dopamine signals how much effort a goal is worth and makes cues pull behaviour toward a reward.")
d3 = DescriptionItem("Reward learning", "A burst or pause in dopamine activity marks whether an outcome was better or worse than expected.")

table = Table(["Pathway", "From", "To", "Main role"], [["Nigrostriatal", "Substantia nigra", "Striatum", "Movement"], ["Mesolimbic", "VTA", "Nucleus accumbens", "Motivation"], ["Mesocortical", "VTA", "Prefrontal cortex", "Learning and control"]])

note = Callout("warning", "Dopamine is not simply a pleasure chemical. Its most consistent signal is a prediction error: better than expected or worse than expected.")`

const sourceMemory = `root = Page([lead, stages, circuit, table, note])

lead = Text("**Memory** is a lasting change in the nervous system produced by experience. Different kinds of memory depend on different circuits and different kinds of plasticity.")

stages = Figure("Information passes from encoding to consolidation and then to retrieval, with the hippocampus linking the parts.", [encode, arrow1, consolidate, arrow2, retrieve], "row")
encode = Area("Encoding", [attention, sensory], "blue", "eye", "What gets registered.")
attention = Chip("Attention", "blue")
sensory = Chip("Sensory input", "blue")
arrow1 = Arrow("stabilises")
consolidate = Area("Consolidation", [hippocampus, sleep], "violet", "brain", "Traces become stable.")
hippocampus = Chip("Hippocampus", "violet")
sleep = Chip("Sleep", "blue")
arrow2 = Arrow("recalls")
retrieve = Area("Retrieval", [recall, reconsolidate], "teal", "repeat", "Remembering changes the trace.")
recall = Chip("Recall", "teal")
reconsolidate = Chip("Reconsolidation", "teal")

circuit = DescriptionList([d1, d2, d3])
d1 = DescriptionItem("Explicit memory", "Facts and events you can describe, depending on the hippocampus and medial temporal lobe.")
d2 = DescriptionItem("Implicit memory", "Skills and habits that show up in performance, depending on the basal ganglia and cerebellum.")
d3 = DescriptionItem("Working memory", "A short-lived buffer in prefrontal circuits that holds information while you use it.")

table = Table(["System", "Example", "Key region"], [["Episodic", "Yesterday's walk", "Hippocampus"], ["Semantic", "The capital of Japan", "Temporal cortex"], ["Procedural", "Riding a bicycle", "Basal ganglia"], ["Working", "Holding a phone number", "Prefrontal cortex"]])

note = Callout("note", "Memory is reconstructive: each recall brings the trace into a labile state and can update it before it is stored again.")`

const sourcePlasticity = `root = Page([lead, diagramText, kinds, table, note])

lead = Text("**Plasticity** is the ability of the nervous system to change its connections with experience. It happens during development, in learning, and after injury.")

diagramText = Figure("Repeated activity strengthens some synapses, while unused connections are pruned: the circuit is shaped by use.", [activity, arrow1, strengthen, arrow2, prune], "row")
activity = Area("Activity", [ltp, ltd], "blue", "zap", "Patterns of firing.")
ltp = Chip("High frequency", "blue")
ltd = Chip("Low frequency", "blue")
arrow1 = Arrow("shapes")
strengthen = Area("Strengthen", [synapse, spines], "violet", "layers", "Long-term potentiation.")
synapse = Chip("Synapse", "violet")
spines = Chip("Dendritic spines", "violet")
arrow2 = Arrow("or")
prune = Area("Prune", [unused, glia], "teal", "repeat", "Connections left out go away.")
unused = Chip("Unused synapses", "teal")
glia = Chip("Microglia", "teal")

kinds = Table(["Kind", "When", "What changes"], [["Synaptic plasticity", "Learning and memory", "Strength of existing connections"], ["Structural plasticity", "Development and injury", "Dendritic spines, axons and new neurons"], ["Homeostatic plasticity", "Ongoing", "Overall activity kept in range"], ["Critical periods", "Early development", "Windows when experience shapes circuits strongly"]])

note = Callout("tip", "Long-term potentiation is a cellular model of learning: strong, repeated stimulation makes a synapse respond more strongly to the same input.")`

const sourceHippocampus = `root = Page([lead, pathway, parts, note])

lead = Text("The **hippocampus** is a curved structure in the medial temporal lobe that builds a map of space and binds experiences into lasting memories.")

pathway = Figure("Cortex sends information through the entorhinal cortex; the hippocampus processes it and projects back out.", [cortex, arrow1, entorhinal, arrow2, hippocampus, arrow3, output], "row")
cortex = Chip("Cortex", "blue", "brain")
arrow1 = Arrow("sends to")
entorhinal = Area("Entorhinal cortex", [grid, place], "violet", "layers", "Gateway into the hippocampus.")
grid = Chip("Grid cells", "violet")
place = Chip("Place cells", "violet")
arrow2 = Arrow("drives")
hippocampus = Area("Hippocampus", [dentate, ca3, ca1], "amber", "brain", "Forms and recalls memories.")
dentate = Chip("Dentate gyrus", "amber")
ca3 = Chip("CA3", "amber")
ca1 = Chip("CA1", "amber")
arrow3 = Arrow("projects to")
output = Chip("Cortex and subcortex", "teal")
parts = Table(["Part", "Role"], [["Dentate gyrus", "Separates overlapping inputs"], ["CA3", "Completes patterns from partial cues"], ["CA1", "Outputs the processed memory signal"], ["Entorhinal cortex", "Carries input and output"]])

note = Callout("note", "The dentate gyrus is one of the few places in the adult brain where new neurons are born.")`

const sourceAlzheimer = `root = Page([lead, pathway, signs, note])

lead = Text("**Alzheimer’s disease** is a progressive condition in which connections in the brain weaken, especially in memory circuits, as amyloid plaques and tau tangles accumulate.")

pathway = Figure("Amyloid gathers between neurons and tau tangles form inside them; synapses then fail and whole circuits are lost.", [amyloid, arrow1, tau, arrow2, synapse, arrow3, loss], "row")
amyloid = Chip("Amyloid plaques", "blue", "bug", "between cells")
arrow1 = Arrow("with")
tau = Chip("Tau tangles", "violet", "zap", "inside neurons")
arrow2 = Arrow("damage")
synapse = Chip("Synapses", "amber", "network", "connections fail")
arrow3 = Arrow("leads to")
loss = Chip("Circuit loss", "teal", "layers", "memory and cognition decline")
signs = Table(["What changes", "Early sign"], [["Hippocampus and entorhinal cortex", "Trouble forming new memories"], ["Temporal and parietal cortex", "Word finding and spatial confusion"], ["Frontal cortex", "Planning and judgement"]])

note = Callout("warning", "Most cases are late-onset and involve age plus many genes; rare early-onset forms follow single mutations.")`

const sourceComponents = `root = Page([heading, text, table, list, accordion, steps, cards, figure, chartBars, chartLine, code, diff, walk, callout, logos, terminal, agent, chat])

heading = Heading("Every catalogue component", 2)
text = Text("A short intro with a **bold** word and [a concept](concept:synapse).\n\n- First list item\n- Second list item\n\nClosing paragraph.")

table = Table(["Name", "Kind", "Value"], [["Alpha", "bar", "3"], ["Beta", "bar", "7"], ["Gamma", "line", "5"]], "A small table")
list = DescriptionList([d1, d2])
d1 = DescriptionItem("Alpha", "The first thing, with a **definition**.")
d2 = DescriptionItem("Beta", "The second thing.")

accordion = Accordion([a1, a2])
a1 = AccordionItem("First folded section", "Inside the first section.")
a2 = AccordionItem("Second folded section", "Inside the second section.")

steps = Steps([st1, st2])
st1 = StepItem("Open the panel", "Click it once.")
st2 = StepItem("Pick a value", "Then keep going.")

cards = Cards([card1, card2])
card1 = Card("A card with a link", "This one opens a source.", "https://example.com/one")
card2 = Card("A plain card", "No link, just a card.")

figure = Figure("A tiny figure with two nodes and an arrow.", [n1, ar, n2], "row")
n1 = Area("Left area", [c1], "blue", "layers", "One note.")
c1 = Chip("Chip one", "blue")
ar = Arrow("to")
n2 = Chip("Chip two", "teal")

chartBars = Chart("Bars by category: Beta is highest.", [seriesBars], "bars", axisX, axisY, "Example bars")
seriesBars = ChartSeries("Score", [bar1, bar2, bar3])
bar1 = {x: "Alpha", y: 3}
bar2 = {x: "Beta", y: 7}
bar3 = {x: "Gamma", y: 5}
axisX = {title: "Group"}
axisY = {title: "Score", unit: "%"}

chartLine = Chart("Line over x: it rises then dips.", [seriesLine], "line", axisLineX, axisLineY, "Example line")
seriesLine = ChartSeries("Value", [line1, line2, line3])
line1 = {x: 1, y: 2}
line2 = {x: 2, y: 5}
line3 = {x: 3, y: 4}
axisLineX = {title: "Step"}
axisLineY = {title: "Value"}

code = CodeBlock("const answer = 42", "js", "answer.js")
diff = CodeDiff("const a = 1", "const a = 2", "a.js")
walk = CodeWalkthrough([w1, w2], "answer.js")
w1 = WalkthroughStep("First step", "Start with one.", "const a = 1")
w2 = WalkthroughStep("Second step", "Then change it.", "const a = 2")
callout = Callout("tip", "A quiet tip for the reader.")
logos = Logos(["Vue", "Vite"])
terminal = TerminalReplay([te1, te2], "~/demo")
te1 = TerminalEntry("npm test", "✔ passed", "Run the tests")
te2 = TerminalEntry("npm run build", "built in 2s")
agent = AgentReplay([ap, astep, aa])
ap = AgentPrompt("What is a synapse?", "Watch one tool call.")
astep = AgentStep("Reading the page", "Read the page", "search", "Found a paragraph", "Check the source.")
aa = AgentAnswer("It is a gap.")
chat = Chat([m1, m2])
m1 = ChatMessage("user", "What is a synapse?")
m2 = ChatMessage("assistant", "The gap where one neuron signals the next.")`

const SOURCES = {
  neuro: [
    {
      title: 'Neuroscience — Nature Reviews',
      url: 'https://www.nature.com/subjects/neuroscience',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      date: '2024-03-12',
      snippet: 'Reviews and research highlights across molecular, cellular and cognitive neuroscience.',
    },
    {
      title: 'From molecules to mind',
      url: 'https://www.nature.com/articles/nrn.2017.7',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      date: '2017-02-01',
      snippet: 'How molecules, cells and circuits give rise to behaviour and disease.',
    },
    {
      title: 'Multipolar neuron — Wikimedia Commons',
      url: 'https://commons.wikimedia.org/wiki/File:Blausen_0657_MultipolarNeuron.png',
      kind: 'image',
      via: 'monid/wikimedia/search',
      provider: 'wikimedia',
      credit: 'Blausen Medical · CC BY 3.0',
      date: '2014-10-20',
      image:
        'https://thumb.wikimedia.org/wikipedia/commons/thumb/1/10/Blausen_0657_MultipolarNeuron.png/960px-Blausen_0657_MultipolarNeuron.png',
      snippet: 'Diagram of a multipolar neuron showing its dendrites, cell body and axon.',
    },
  ],
  neuron: [
    {
      title: 'The Neuron — Purves, Neuroscience',
      url: 'https://www.ncbi.nlm.nih.gov/books/NBK11005/',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'The structure and signalling of neurons, from dendrites to axon terminals.',
    },
    {
      title: 'Action potentials and myelination',
      url: 'https://www.nature.com/articles/nrn.2017.13',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'How ion channels and myelin sheaths shape the action potential.',
    },
  ],
  synapse: [
    {
      title: 'The Synapse — Molecular Biology of the Cell',
      url: 'https://www.ncbi.nlm.nih.gov/books/NBK10709/',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'The cell biology of neurotransmitter release and reception at the synapse.',
    },
    {
      title: 'Synaptic transmission — Khan Academy',
      url: 'https://www.khanacademy.org/science/biology/human-biology/neuron-nervous-system/v/the-synapse',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'A short walkthrough of chemical and electrical signalling across a synapse.',
    },
  ],
  dopamine: [
    {
      title: 'Dopamine modulates reward-prediction errors',
      url: 'https://www.nature.com/articles/nrn.2016.60',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'Dopamine signals whether an outcome was better or worse than expected.',
    },
    {
      title: 'Dopamine pathways — Nature Reviews',
      url: 'https://www.nature.com/subjects/dopamine',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'An overview of the main dopamine pathways and their roles in the brain.',
    },
  ],
  memory: [
    {
      title: 'Memory consolidation — Nature Reviews',
      url: 'https://www.nature.com/subjects/memory',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'How newly learned information becomes stable in the brain.',
    },
    {
      title: 'The hippocampus and memory',
      url: 'https://www.nature.com/articles/nrn.2019.3',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'The hippocampus binds experiences into lasting memories.',
    },
  ],
  plasticity: [
    {
      title: 'Synaptic plasticity — Cold Spring Harbor',
      url: 'https://www.ncbi.nlm.nih.gov/books/NBK11157/',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'Long-term potentiation and depression as cellular models of learning.',
    },
    {
      title: 'Experience-dependent plasticity',
      url: 'https://www.nature.com/subjects/neuroplasticity',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'How experience changes the strength and structure of neural circuits.',
    },
  ],
  hippocampus: [
    {
      title: 'The Hippocampus — Purves, Neuroscience',
      url: 'https://www.ncbi.nlm.nih.gov/books/NBK11011/',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'Anatomy and function of the hippocampus and entorhinal cortex.',
    },
    {
      title: 'Memory and the hippocampus — Nature Reviews',
      url: 'https://www.nature.com/subjects/hippocampus',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'Research highlights on memory formation and retrieval in the hippocampus.',
    },
  ],
  alzheimer: [
    {
      title: 'Alzheimer’s disease — Nature Reviews',
      url: 'https://www.nature.com/subjects/alzheimers-disease',
      kind: 'web',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'Research on amyloid, tau and the circuits lost in Alzheimer’s disease.',
    },
    {
      title: 'Amyloid, tau and neurodegeneration',
      url: 'https://www.nature.com/articles/nrn.2018.1',
      kind: 'paper',
      via: 'monid/exa/search',
      provider: 'exa',
      snippet: 'How plaques and tangles damage synapses and memory circuits.',
    },
  ],
}

const GHOSTS = {
  'v-neuro': [
    { title: 'Glia', icon: 'layers', region: 'cells', relation: 'part_of', from: 'v-neuro' },
    { title: 'Attention', icon: 'eye', region: 'behaviour', relation: 'related', from: 'v-neuro' },
  ],
  'v-neuron': [
    { title: 'Myelin', icon: 'layers', region: 'cells', relation: 'part_of', from: 'v-neuron' },
  ],
  'v-synapse': [
    { title: 'Addiction', icon: 'repeat', region: 'disease', relation: 'related', from: 'v-synapse' },
    { title: 'Receptor', icon: 'key', region: 'cells', relation: 'part_of', from: 'v-synapse' },
  ],
  'v-dopamine': [
    { title: 'Parkinson’s disease', icon: 'bug', region: 'disease', relation: 'related', from: 'v-dopamine' },
    { title: 'Reward prediction error', icon: 'lightbulb', region: 'behaviour', relation: 'causes', from: 'v-dopamine' },
  ],
  'v-memory': [
    { title: 'Hippocampus', icon: 'brain', region: 'brain', relation: 'part_of', from: 'v-memory' },
    { title: 'Alzheimer’s disease', icon: 'bug', region: 'disease', relation: 'related', from: 'v-memory' },
  ],
  'v-plasticity': [
    { title: 'Long-term potentiation', icon: 'zap', region: 'circuits', relation: 'example_of', from: 'v-plasticity' },
    { title: 'Synaptic pruning', icon: 'repeat', region: 'circuits', relation: 'related', from: 'v-plasticity' },
  ],
}

const RELATED = {
  'v-neuro': [
    { title: 'Neuron', icon: 'network', relation: 'part_of', blurb: 'The cell that carries signals' },
    { title: 'Synapse', icon: 'zap', relation: 'part_of', blurb: 'Where one cell passes a signal to the next' },
    { title: 'Dopamine', icon: 'flask', relation: 'related', blurb: 'A neurotransmitter tied to reward and movement' },
    { title: 'Memory', icon: 'clock', relation: 'related', blurb: 'How experience leaves a lasting change' },
  ],
  'v-neuron': [
    { title: 'Synapse', icon: 'zap', relation: 'leads_to', blurb: 'The junction where neurons talk' },
    { title: 'Neurotransmitter', icon: 'flask', relation: 'related', blurb: 'The chemical that crosses the gap' },
    { title: 'Action potential', icon: 'zap', relation: 'leads_to', blurb: 'The all-or-nothing electrical pulse' },
    { title: 'Glia', icon: 'layers', relation: 'contrasts', blurb: 'Supporting cells that speed up signals' },
  ],
  'v-synapse': [
    { title: 'Plasticity', icon: 'repeat', relation: 'leads_to', blurb: 'How synapses strengthen or weaken with use' },
    { title: 'Dopamine', icon: 'flask', relation: 'example_of', blurb: 'A transmitter involved in reward learning' },
    { title: 'Neuron', icon: 'network', relation: 'part_of', blurb: 'The cell that sends and receives the signal' },
  ],
  'v-dopamine': [
    { title: 'Parkinson’s disease', icon: 'bug', relation: 'causes', blurb: 'Movement disorder from lost dopamine neurons' },
    { title: 'Reward learning', icon: 'lightbulb', relation: 'leads_to', blurb: 'Learning from better or worse outcomes' },
    { title: 'Memory', icon: 'clock', relation: 'related', blurb: 'How outcomes become lasting memories' },
  ],
  'v-memory': [
    { title: 'Plasticity', icon: 'repeat', relation: 'leads_to', blurb: 'The cellular basis of learning and memory' },
    { title: 'Hippocampus', icon: 'brain', relation: 'part_of', blurb: 'The structure that binds experiences together' },
    { title: 'Alzheimer’s disease', icon: 'bug', relation: 'related', blurb: 'A disease that damages memory circuits' },
  ],
  'v-plasticity': [
    { title: 'Synapse', icon: 'zap', relation: 'part_of', blurb: 'The junction whose strength changes with use' },
    { title: 'Memory', icon: 'clock', relation: 'used_in', blurb: 'The lasting result of plastic change' },
    { title: 'Learning', icon: 'graduation-cap', relation: 'leads_to', blurb: 'Behaviour shaped by experience' },
  ],
  'v-hippocampus': [
    { title: 'Memory', icon: 'clock', relation: 'part_of', blurb: 'Where the hippocampus builds lasting traces' },
    { title: 'Neuron', icon: 'network', relation: 'related', blurb: 'Cells that carry signals into the circuit' },
    { title: 'Plasticity', icon: 'repeat', relation: 'related', blurb: 'Changes in connections behind learning' },
  ],
  'v-alzheimer': [
    { title: 'Memory', icon: 'clock', relation: 'related', blurb: 'The kind of memory Alzheimer’s damages first' },
    { title: 'Synapse', icon: 'zap', relation: 'causes', blurb: 'The connections that fail as the disease progresses' },
    { title: 'Hippocampus', icon: 'brain', relation: 'related', blurb: 'An early region affected by the disease' },
  ],
}

const BASE_VIEWS = [
  {
    id: 'v-neuro',
    session_id: 'fixture-neuro',
    parent_id: null,
    edge: 'start',
    title: 'Neuroscience',
    icon: 'brain',
    region: 'brain',
    summary: 'How the nervous system works, from molecules to behaviour.',
    source: sourceNeuroscience,
    sources: SOURCES.neuro,
    related: RELATED['v-neuro'],
    ghosts: GHOSTS['v-neuro'],
    known: false,
    position: null,
    ask: {
      piece: 'lead',
      axis: 'density',
      prompt: 'Less text here?',
      options: [
        { label: 'Less', value: 'concise' },
        { label: 'More', value: 'rich' },
      ],
      answered: false,
    },
  },
  {
    id: 'v-neuron',
    session_id: 'fixture-neuro',
    parent_id: 'v-neuro',
    edge: 'deeper',
    title: 'Neuron',
    icon: 'network',
    region: 'cells',
    summary: 'The excitable cell that carries signals in the nervous system.',
    source: sourceNeuron,
    sources: SOURCES.neuron,
    related: RELATED['v-neuron'],
    ghosts: GHOSTS['v-neuron'],
    known: false,
    position: null,
  },
  {
    id: 'v-synapse',
    session_id: 'fixture-neuro',
    parent_id: 'v-neuron',
    edge: 'deeper',
    title: 'Synapse',
    icon: 'zap',
    region: 'cells',
    summary: 'Where one neuron passes a signal to the next.',
    source: sourceSynapse,
    sources: SOURCES.synapse,
    related: RELATED['v-synapse'],
    ghosts: GHOSTS['v-synapse'],
    known: false,
    position: null,
  },
  {
    id: 'v-dopamine',
    session_id: 'fixture-neuro',
    parent_id: 'v-neuro',
    edge: 'beside',
    title: 'Dopamine',
    icon: 'flask',
    region: 'molecules',
    summary: 'A neurotransmitter that shapes movement, motivation and reward learning.',
    source: sourceDopamine,
    sources: SOURCES.dopamine,
    related: RELATED['v-dopamine'],
    ghosts: GHOSTS['v-dopamine'],
    known: false,
    position: null,
  },
  {
    id: 'v-memory',
    session_id: 'fixture-neuro',
    parent_id: 'v-synapse',
    edge: 'deeper',
    title: 'Memory',
    icon: 'clock',
    region: 'behaviour',
    summary: 'How experience leaves a lasting change in the nervous system.',
    source: sourceMemory,
    sources: SOURCES.memory,
    related: RELATED['v-memory'],
    ghosts: GHOSTS['v-memory'],
    known: false,
    position: null,
  },
  {
    id: 'v-plasticity',
    session_id: 'fixture-neuro',
    parent_id: 'v-synapse',
    edge: 'beside',
    title: 'Plasticity',
    icon: 'repeat',
    region: 'circuits',
    summary: 'The ability of circuits to change their connections with experience.',
    source: sourcePlasticity,
    sources: SOURCES.plasticity,
    related: RELATED['v-plasticity'],
    ghosts: GHOSTS['v-plasticity'],
    known: false,
    position: null,
  },
  {
    id: 'v-hippocampus',
    session_id: 'fixture-neuro',
    parent_id: 'v-neuro',
    edge: 'deeper',
    title: 'Hippocampus',
    icon: 'brain',
    region: 'brain',
    summary: 'The curved structure that maps space and binds experiences into memories.',
    source: sourceHippocampus,
    sources: SOURCES.hippocampus,
    related: RELATED['v-hippocampus'],
    ghosts: [],
    known: false,
    position: null,
  },
  {
    id: 'v-alzheimer',
    session_id: 'fixture-neuro',
    parent_id: 'v-memory',
    edge: 'beside',
    title: 'Alzheimer’s disease',
    icon: 'bug',
    region: 'disease',
    summary: 'A progressive condition that weakens synapses and memory circuits as plaques and tangles build.',
    source: sourceAlzheimer,
    sources: SOURCES.alzheimer,
    related: RELATED['v-alzheimer'],
    ghosts: [],
    known: false,
    position: null,
  },
  {
    id: 'v-components',
    session_id: 'fixture-neuro',
    parent_id: 'v-neuro',
    edge: 'beside',
    title: 'Catalogue',
    icon: 'layers',
    region: 'brain',
    summary: 'A view with every component in Explore’s catalogue, for checking selection.',
    source: sourceComponents,
    sources: SOURCES.neuro,
    related: RELATED['v-neuro'],
    ghosts: [],
    known: false,
    position: null,
  },
]

export const FIXTURE_SESSION = {
  id: 'fixture-neuro',
  topic: 'Neuroscience',
  regions: FIXTURE_REGIONS,
  prefs: { ...DEFAULT_PREFS },
  trail: ['v-neuro', 'v-neuron', 'v-synapse', 'v-dopamine', 'v-memory', 'v-hippocampus', 'v-alzheimer'],
  links: [],
  created_at: '2026-12-16T09:00:00Z',
}

const clone = (value) => JSON.parse(JSON.stringify(value))

export const FIXTURE_VIEWS = clone(BASE_VIEWS)

function genericSource({ title, region, icon, description }) {
  const safeTitle = json(title)
  const safeDescription = json(description || `${title} belongs to the ${region || 'topic'} side of this map.`)
  const safeRegion = json(region || 'related')
  const safeIcon = json(icon || 'lightbulb')
  return `root = Page([lead, figure, note])

lead = Text(${safeDescription})
figure = Figure("Where it sits in the map", [from, arrow, here], "row")
from = Chip(${safeRegion}, "blue", ${safeIcon})
arrow = Arrow("leads to")
here = Chip(${safeTitle}, "violet")
note = Callout("note", "This view was generated from a ghost on the map and can now be explored like any other.")`
}

function generatedView(title, { region = 'related', icon = 'lightbulb', parent_id = null, edge = 'ghost', description } = {}) {
  const known = BASE_VIEWS.find((view) => view.title.toLowerCase() === String(title).toLowerCase())
  if (known) return { ...clone(known), parent_id: parent_id ?? known.parent_id, edge: edge ?? known.edge }
  const id = `v-${String(title).toLowerCase().replace(/[^a-z0-9]+/g, '-')}`
  const source = genericSource({ title, region, icon, description })
  return {
    id,
    session_id: 'fixture-neuro',
    parent_id,
    edge,
    title,
    icon,
    region,
    summary: description || `${title}, a nearby part of the map.`,
    source,
    sources: [
      {
        title: `${title} — overview`,
        url: `https://en.wikipedia.org/wiki/${encodeURIComponent(String(title).replace(/\s+/g, '_'))}`,
        kind: 'web',
        via: 'monid/exa/search',
        provider: 'exa',
        snippet: `A quick overview of ${title} from Wikipedia.`,
      },
    ],
    related: [],
    ghosts: [],
    known: false,
    position: null,
  }
}

function comparisonView(a, b) {
  const id = `cmp:${a.id}|${b.id}`
  const title = `${a.title} · ${b.title}`
  const source = `root = Page([lead, table, fig, note])

lead = Text("A side-by-side look at **${a.title.replace(/"/g, '')}** and **${b.title.replace(/"/g, '')}**.")
table = Table(["", ${json(a.title)}, ${json(b.title)}], [["Focus", ${json(a.summary || a.title)}, ${json(b.summary || b.title)}], ["Where it sits", ${json(a.region || '—')}, ${json(b.region || '—')}], ["Relation", "One side of the comparison", "The other side"]])
fig = Figure("The two views compared", [left, arrow, right], "row")
left = Chip(${json(a.title)}, "blue")
arrow = Arrow("versus")
right = Chip(${json(b.title)}, "violet")
note = Callout("note", "Comparing views keeps both in the same place on the map so the difference is easy to revisit.")`
  return {
    id,
    session_id: 'fixture-neuro',
    parent_id: a.id,
    edge: 'compare',
    title,
    icon: 'repeat',
    region: a.region || b.region || 'brain',
    summary: `Side by side: ${a.title} and ${b.title}.`,
    source,
    sources: [...(a.sources || []).slice(0, 1), ...(b.sources || []).slice(0, 1)],
    related: [
      { title: a.title, icon: a.icon || 'lightbulb', relation: 'related' },
      { title: b.title, icon: b.icon || 'lightbulb', relation: 'related' },
    ],
    ghosts: [],
    known: false,
    position: null,
  }
}

export function createFixtureTransport({ tick = 16, statusTick = 220, visualTick = 1600, hasPrefs = true } = {}) {
  let session = clone(FIXTURE_SESSION)
  session.trail = []
  const views = new Map(BASE_VIEWS.map((view) => [view.id, clone(view)]))
  let sessions = [
    { id: session.id, topic: session.topic, created_at: session.created_at, views: BASE_VIEWS.length },
    { id: 'fixture-plasticity', topic: 'Plasticity and memory', created_at: '2026-12-15T18:20:00Z', views: 4 },
    { id: 'fixture-dopamine', topic: 'Dopamine and reward', created_at: '2026-12-14T11:05:00Z', views: 5 },
  ]
  let counter = 0

  const delayTicks = async (signal) => {
    await sleep(tick)
    if (signal?.aborted) throw new Error('aborted')
  }

  const waitStatus = async (signal) => {
    await sleep(statusTick)
    if (signal?.aborted) throw new Error('aborted')
  }

  function visualFor(view) {
    if (!view) return null
    if ((view.id === 'v-neuro' || view.title === 'Neuroscience') && view.source.includes('sketch = Diagram') && !/<\/svg>/.test(view.source)) {
      return { ...clone(view), source: sourceNeuroscienceDrawn }
    }
    return null
  }

  async function emitTokens(text, onEvent, signal) {
    const size = Math.max(24, Math.ceil(text.length / 46))
    for (let i = 0; i < text.length; i += size) {
      if (signal?.aborted) throw new Error('aborted')
      onEvent('token', { type: 'token', text: text.slice(i, i + size) })
      await delayTicks(signal)
    }
  }

  async function streamView(view, onEvent, signal, opts = {}) {
    const { single = false, sourceText = '', provisionalTitle, startSession = false } = opts
    // Contract v2: provisional plan arrives at once, before any slow work, with the final id.
    onEvent('plan', {
      type: 'plan',
      view: {
        id: view.id,
        title: provisionalTitle ?? view.title,
        icon: '',
        region: '',
        parent_id: view.parent_id,
        edge: view.edge,
        provisional: true,
      },
    })
    await waitStatus(signal)
    if (single) {
      onEvent('status', { type: 'status', text: 'Rewriting the piece' })
      await waitStatus(signal)
      onEvent('plan', {
        type: 'plan',
        view: {
          id: view.id,
          title: view.title,
          icon: view.icon,
          region: view.region,
          parent_id: view.parent_id,
          edge: view.edge,
          provisional: false,
        },
      })
      await emitTokens(sourceText, onEvent, signal)
      onEvent('meta', { type: 'meta', related: view.related, ghosts: view.ghosts, summary: view.summary })
      await sleep(Math.max(30, tick * 2))
      onEvent('done', { type: 'done', view })
      return
    }
    onEvent('status', { type: 'status', text: 'Searching recent papers · Monid' })
    await waitStatus(signal)
    for (const source of view.sources ?? []) {
      if (source.kind === 'image' || source.image) {
        onEvent('status', { type: 'status', text: 'Fetching an image · Monid' })
      }
      onEvent('source', { type: 'source', source })
      await sleep(Math.max(20, tick))
    }
    onEvent('status', { type: 'status', text: 'Reading sources and sketching the view' })
    await waitStatus(signal)
    onEvent('plan', {
      type: 'plan',
      view: {
        id: view.id,
        title: view.title,
        icon: view.icon,
        region: view.region,
        parent_id: view.parent_id,
        edge: view.edge,
        provisional: false,
      },
    })
    if (startSession) {
      session.regions = clone(FIXTURE_REGIONS)
      onEvent('session', { type: 'session', session: clone(session) })
    }
    await emitTokens(view.source, onEvent, signal)
    onEvent('meta', { type: 'meta', related: view.related, ghosts: view.ghosts, summary: view.summary })
    await sleep(Math.max(24, tick * 2))
    onEvent('done', { type: 'done', view })
    const drawn = visualFor(view)
    if (drawn) {
      await sleep(visualTick)
      if (signal?.aborted) throw new Error('aborted')
      views.set(drawn.id, clone(drawn))
      onEvent('visual', { type: 'visual', view: clone(drawn) })
    }
  }

  function findNextView(fromId, gesture, text = '') {
    const from = views.get(fromId)
    const all = [...views.values()]
    const fresh = all.filter((view) => !session.trail.includes(view.id) && view.id !== fromId)
    const lower = String(text || '').toLowerCase()
    if (lower) {
      const byTitle = all.find((view) => view.id !== fromId && lower.includes(view.title.toLowerCase()))
      if (byTitle) return byTitle
    }
    const plan = {
      'v-neuro|deeper': 'v-neuron',
      'v-neuro|beside': 'v-dopamine',
      'v-neuron|deeper': 'v-synapse',
      'v-neuron|beside': 'v-plasticity',
      'v-synapse|deeper': 'v-memory',
      'v-synapse|beside': 'v-plasticity',
      'v-dopamine|deeper': 'v-memory',
      'v-memory|beside': 'v-plasticity',
    }
    const preferred = plan[`${fromId}|${gesture}`]
    if (preferred && !session.trail.includes(preferred)) return views.get(preferred)
    if (fresh.length) return fresh[0]
    const fallback = generatedView(text ? String(text).slice(0, 32) : `${from?.title || 'New'} close up`, {
      region: from?.region || 'brain',
      icon: from?.icon || 'lightbulb',
      parent_id: fromId,
      edge: gesture,
      description: `A new view opened from ${from?.title || 'the current view'}.`,
    })
    counter += 1
    fallback.id = `${fallback.id}-${counter}`
    views.set(fallback.id, fallback)
    return fallback
  }

  function record(view, fromId, gesture) {
    const stored = clone(view)
    stored.parent_id = stored.parent_id ?? fromId ?? null
    stored.edge = stored.edge ?? gesture
    views.set(stored.id, stored)
    if (stored.id !== fromId && !session.trail.includes(stored.id)) session.trail.push(stored.id)
    return stored
  }

  async function writeView(view, onEvent, signal, opts = {}) {
    const stored = record(view, opts.fromId, opts.gesture)
    await streamView(stored, onEvent, signal, opts)
  }

  function replacementFor(view, piece, gesture, text) {
    const ref = piece?.ref
    if (!ref) return null
    const label = String(text || '').trim()
    const sentence =
      gesture === 'rewrite' && !label
        ? `A shorter, clearer look at ${String(piece.label || piece.text || ref).slice(0, 80)}.`
        : label || `A different angle on ${String(piece.label || piece.text || ref).slice(0, 80)}.`
    const statement = `${ref} = Text(${json(sentence)})`
    return { statement, source: mergeStatement(view.source, ref, statement) }
  }

  const transport = {
    async profile() {
      return { prefs: clone(session.prefs), has_prefs: hasPrefs }
    },
    async sessions() {
      return clone(
        sessions
          .map((entry) => ({
            ...entry,
            views: String(entry.id) === String(session.id) ? views.size : entry.views,
          }))
          .sort((a, b) => String(b.created_at || '').localeCompare(String(a.created_at || ''))),
      )
    },
    async session(id) {
      const base = clone(FIXTURE_SESSION)
      if (id && id !== base.id) base.id = id
      const meta = sessions.find((entry) => String(entry.id) === String(base.id))
      if (meta) {
        base.topic = meta.topic
        base.created_at = meta.created_at
      }
      return {
        session: base,
        views: [...views.values()].map((view) => clone(visualFor(view) ?? view)),
      }
    },
    async prefs(prefs) {
      session.prefs = { ...(session.prefs || {}), ...(prefs || {}) }
      return { prefs: clone(session.prefs) }
    },
    async known({ view_id, known }) {
      const view = views.get(view_id)
      if (!view) return { view: null }
      view.known = Boolean(known)
      return { view: clone(view) }
    },
    async remove(id) {
      sessions = sessions.filter((entry) => String(entry.id) !== String(id))
      return { ok: true }
    },
    async prefetch() {
      return { ok: true, key: '' }
    },
    async start(params, onEvent, signal) {
      const topic = String(params.topic || 'neuroscience').trim()
      session = clone(FIXTURE_SESSION)
      session.topic = topic.charAt(0).toUpperCase() + topic.slice(1)
      session.created_at = new Date().toISOString()
      session.regions = []
      session.trail = []
      session.prefs = { ...(session.prefs || {}), ...(params.prefs || {}) }
      sessions = sessions.filter((entry) => String(entry.id) !== String(session.id))
      sessions.unshift({
        id: session.id,
        topic: session.topic,
        created_at: session.created_at,
        views: 1,
      })
      // start with a fresh copy of the first view, still without its drawing
      views.set('v-neuro', { ...clone(BASE_VIEWS[0]), source: sourceNeuroscience })
      onEvent('session', { type: 'session', session: clone(session) })
      const first = views.get('v-neuro')
      await writeView(first, onEvent, signal, {
        fromId: null,
        gesture: 'start',
        provisionalTitle: session.topic,
        startSession: true,
      })
    },
    async step(params, onEvent, signal) {
      const fromId = params.from_view_id || session.trail.at(-1) || 'v-neuro'
      const from = views.get(fromId) || views.get('v-neuro')
      const gesture = params.gesture
      const piece = params.piece || null
      if (gesture === 'compare') {
        const other = views.get(params.compare_with)
        if (!other) throw new Error('Pick another view to compare')
        const view = comparisonView(from, other)
        await writeView(view, onEvent, signal, { fromId, gesture, provisionalTitle: view.title })
        return
      }
      if (gesture === 'ghost') {
        const ghost = params.ghost || {}
        const view = generatedView(ghost.title || 'New view', {
          region: ghost.region,
          icon: ghost.icon,
          parent_id: ghost.from || fromId,
          edge: 'ghost',
          description: ghost.title ? `${ghost.title} sits near ${from?.title || 'the current view'}.` : undefined,
        })
        await writeView(view, onEvent, signal, { fromId, gesture, provisionalTitle: ghost.title || view.title })
        return
      }
      const replaceable =
        (piece?.kind === 'block' || (piece?.kind === 'span' && piece?.grain === 'text')) &&
        Boolean(piece?.ref) &&
        hasStatementRef(from?.source || '', piece.ref)
      const single = replaceable && (gesture === 'what_if' || gesture === 'rewrite')
      if (single) {
        const answer = params.answer
        if (answer && from?.ask && !from.ask.answered) {
          const option = (from.ask.options || []).find((item) => item.value === answer.value)
          if (option) {
            session.prefs = { ...(session.prefs || {}), [from.ask.axis]: option.value }
            const replacement = replacementFor(from, piece, gesture, '')
            const updated = {
              ...clone(from),
              source: replacement?.source ?? from.source,
              ask: { ...from.ask, answered: true },
            }
            await streamView(updated, onEvent, signal, {
              single: true,
              sourceText: replacement?.statement ?? '',
              provisionalTitle: from.title,
            })
            views.set(updated.id, clone(updated))
            return
          }
        }
        const replacement = replacementFor(from, piece, gesture, params.text)
        if (replacement) {
          const updated = { ...clone(from), source: replacement.source }
          await streamView(updated, onEvent, signal, {
            single: true,
            sourceText: replacement.statement,
            provisionalTitle: from.title,
          })
          views.set(updated.id, clone(updated))
          return
        }
      }
      if (gesture === 'asked' && replaceable && !params.text?.trim()) {
        // Nothing to ask; just keep the current view.
        const updated = clone(from)
        await streamView(updated, onEvent, signal, {
          single: true,
          sourceText: '',
          provisionalTitle: from.title,
        })
        return
      }
      if (gesture === 'asked' && replaceable) {
        const replacement = replacementFor(from, piece, 'asked', params.text)
        if (replacement) {
          const updated = { ...clone(from), source: replacement.source }
          await streamView(updated, onEvent, signal, {
            single: true,
            sourceText: replacement.statement,
            provisionalTitle: from.title,
          })
          views.set(updated.id, clone(updated))
          return
        }
      }
      const next = findNextView(
        fromId,
        gesture,
        params.text || (piece?.kind === 'span' ? piece.ref : piece?.text) || '',
      )
      const provisionalTitle =
        gesture === 'asked' && params.text?.trim()
          ? params.text.trim()
          : piece?.kind === 'related' || piece?.kind === 'span'
            ? piece.ref
            : from?.title || next.title
      await writeView(next, onEvent, signal, { fromId, gesture, provisionalTitle })
    },
  }
  return transport
}
