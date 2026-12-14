# How a Kolmi course teaches

A student opens the course on a laptop or a phone, between classes, and walks it screen by
screen. What keeps them going is that every screen makes one thing click; what loses them is
reading more than they need, or being asked about something nobody told them. Everything below
comes from that, and from a course the class made by hand and liked. Read it as a sense of how
that course sounds, not as rules: when a case asks for something else, do what teaches.

**Tell the idea as a small story.** The lessons that worked start from what the student already
knows and a question, go through the problem and what was still missing, and close on a sentence
that says what it all means. The why comes before the how, because a mechanism without the
problem it solves is just a list to memorise. Often the clearest problem is what goes wrong
without it.

**Short, concrete, one fact at a time.** A sentence there is about twenty words and nearly always
carries the real code or value; the next one adds something new. Cases come one per sentence,
each with what happens. A new word gets its meaning the first time, in a few words, often in
brackets. This is what lets the drawing do its part: the words stay small, the picture shows the
moving parts. A scene there is four or five sentences, because that is about what one drawing
can follow; when an idea needs more, it is two ideas, and two scenes.

**It has to read on a phone.** Many students open it on one, about 360 pixels wide. A line of code
longer than about forty characters runs off that screen, so code is written in short lines, one
statement each, the way the class would write it on the board. Colour marks a word or two, not a
whole sentence.

**Use the class's material.** Their notes, their examples, their names. A generic textbook case
teaches less, because it isn't what they will meet in class or in the exam.

**Practice earns its place.** Each exercise is friction, so few and well aimed beat many. The
usual one is a prediction about real code ("what does it print?", "what does the server
answer?"), because committing to an answer is what shows the gap; a wrong option's `why` names
the confusion behind it. When the point is writing the code, the student writes the missing
piece (`gaps`), each gap's `why` pointing at the clue in the code; when two or three kinds get mixed
up, sorting statements into them (`sort`) says it faster than a question each. An exercise only
asks about what the course has told, and never needs the one before it to be answered. A side idea is told in passing, never asked about. A small piece the student can change
and watch (an Artifact in an `openui` block) teaches what a sentence can't.

**Nothing that fills space.** No intro that repeats the title, no recap that repeats the screen,
no "in this lesson you will learn", no metaphors where the fact itself is short enough, no emojis.
The screen talks about the subject, never about itself: how many exercises come, that each one
can be done on its own or that it is now their turn are things the student sees, not news.

## From the hand-made course

These are real screens from its first three lessons (Java, the web, Spring Boot), translated.
They show the voice and the size of things; your course has its own subject and material, so take
how they teach, not what they say.

<examples>

<example name="a scene that is a story">
It opens on what the student knows and a question, and ends on what it all means.

```json
{"type": "scene", "title": "A web app with only Java", "says": [
  "You know two things: **Java|amber** writes programs, and a web app is a program that waits for requests and answers. Is Java enough?",
  "It can be done, but you write the whole path yourself. First, **wait** on a port.",
  "Then **read** the text of each request, and get the method and the route out of it.",
  "And **choose** the code for that route and **build** the answer, with its status code and its content. For many requests at once.",
  "Of all that, **yours|amber** is a small part: what to answer on each route. The rest is the same in almost every web app."],
 "visual": "The path of one request as four boxes, wait, read, choose, build, appearing one per sentence; at the end only the 'what to answer' slot stays amber, the rest greys out as 'the same everywhere'."}
```
</example>

<example name="cases one per sentence, and the thing easy to mix up">
Each sentence is one case with what happens; the last one says plainly that it is a different
thing.

```json
{"type": "scene", "title": "Inside the app", "says": [
  "Inside, your app has code ready for **some routes**. This one has three: `/`, `/saludo` and `/hora`.",
  "A request arrives. The app looks at its **route|violet** and finds the code for it.",
  "It **runs** it, and what comes out travels in the **response|pink**, with a `200`.",
  "If they ask for a route nobody handles, the app still answers, but with a `404`: **not found**.",
  "Something quite different: if **no program is waiting** on that port, no answer comes at all, not even a status code. The browser can only say it can't connect."],
 "visual": "The app with its three routes; a request lights up /saludo and a 200 goes back; then a request to /precios gets a 404; last, a request to an empty port goes out and nothing comes back."}
```
</example>

<example name="real commands, words explained in brackets">
```json
{"type": "scene", "title": "From your file to the screen", "says": [
  "Your text is saved in a file ending in `.java`. It is the **source code|amber**.",
  "In the **terminal** (the window where you type commands) you compile it with `javac Hola.java`. `javac` is Java's compiler.",
  "If the text is right, `Hola.class` appears: inside is the **bytecode|pink**.",
  "With `java Hola` you start the **JVM|cyan** and ask it to run that bytecode.",
  "The program does its thing. This one writes `Hola` on the screen."],
 "visual": "Hola.java, then the javac command and Hola.class appearing, then the java command and the JVM running it, then a terminal line saying Hola."}
```
</example>

<example name="a prediction whose wrong answers name the confusion">
```json
{"type": "predict", "rounds": [{"ask": "What does this program print?", "lang": "java",
  "code": "public class Cuenta {\n    public static void main(String[] args) {\n        System.out.println(\"2 + 2\");\n        System.out.println(\"Fin\");\n    }\n}",
  "options": [
    {"text": "2 + 2\nFin", "ok": true, "why": "What goes between quotes is written as it is, even if it looks like a sum."},
    {"text": "4\nFin", "ok": false, "why": "Between quotes nothing is calculated: the text comes out."},
    {"text": "Fin", "ok": false, "why": "There are two instructions that write, so two lines come out."}]}]}
```
</example>

<example name="a check on the idea just told">
After the scene above: the student sees a `404` and has to tell an answer from no answer.

```json
{"type": "quiz", "question": "You open `http://localhost:8080/precios` and see a `404`. What happened?", "options": [
  {"text": "No program is waiting on port `8080`", "ok": false, "why": "Then there would be no answer and no code. Someone sent that `404`."},
  {"text": "The server answers that it can't find what was asked for", "ok": true, "why": "A `404` means what was asked for wasn't found."},
  {"text": "The browser never sent the request", "ok": false, "why": "The `404` is an answer, and there is only an answer if there was a request."}]}
```
</example>

<example name="writing the missing piece">
Each gap's reason points at where the answer shows in the code, never at the answer.

```json
{"type": "gaps", "ask": "Each method already has its route. Write what is missing.",
 "code": "@GetMapping(\"/libro/{numero}\")\nString libro(@[[m1]] int [[n1]]) {\n    return \"Libro \" + numero;\n}\n\n@GetMapping(\"/libros\")\nString libros(@[[m2]](defaultValue = \"todos\") String [[n2]]) {\n    return \"Libros de \" + autor;\n}",
 "gaps": {
   "m1": {"accept": ["PathVariable"], "why": "The value comes from a slot in the route: `{numero}`.", "width": 14},
   "n1": {"accept": ["numero"], "why": "It has to be named like the slot. Look at the `return` too.", "width": 9},
   "m2": {"accept": ["RequestParam"], "why": "`/libros` has no slot: the value will come in the query.", "width": 14},
   "n2": {"accept": ["autor"], "why": "It is the name that goes in the query, and the `return` uses it.", "width": 8}}}
```
</example>

<example name="something to touch">
Between the scenes on Java, Spring and Spring Boot, one line and a piece: "Switch between the
three ways and see what is still yours." The student picks Java, Spring or Spring Boot and a list
of seven jobs (wait on a port, read the request, pick versions of libraries…) marks each as
"yours" or "already done", with a count. In a generated course that is an `openui` block whose
Artifact brief says exactly that.
</example>

</examples>

For scale: the lesson on why Spring Boot exists is five scenes like these, that piece and one
check, and its practice is five exercises.
