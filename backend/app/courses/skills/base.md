# How a Kolmi course teaches

A course is a short run of screens a student walks in order. Each screen gives its one idea
the whole stage. Judge each case on its own; these are the habits that work, not a checklist.

- **Start from the class.** The student's own notes and the class pages are the material. Use
  their examples, their names and their way of saying things; add what makes the idea clearer,
  but don't drift into a generic textbook.
- **Concrete before abstract.** Every idea arrives with a real case: a line of code, a number,
  a situation the student can picture. A definition alone doesn't teach.
- **Why it exists, first.** Before how something works, the problem it solves. Often the best
  way in is to show what goes wrong without it (the order placed twice after a reload, the 405
  of a missing mapping), then the fix.
- **Tell it in a scene.** An idea that has moving parts is best told as a scene: a few short
  sentences, one per scroll, while one drawing changes with what each says (a part appears, a
  value changes, a request travels). Let the drawing carry what words would only repeat.
- **Exercises made for this course.** Built from the notes' own cases, not the usual generic
  ones. Never ask about something the course hasn't shown. A few well-aimed exercises beat many:
  each one is friction, so it has to earn its place.
- **Each exercise stands alone.** It never needs the previous one done or remembered.
- **Visuals are a simplified model.** A drawing shows the idea reduced to its moving parts so it
  clicks, not a literal reconstruction of a screen or a system, with a concept in the same colour
  in the words and in the drawing. If a sentence says it better, use the sentence.
- **Explain more than you ask.** A side idea can be told in passing; it never becomes an
  exercise, nor an option in one.
- **A scene is a small story.** The lessons the student liked most open from what they already
  know and a question ("You know two things… is Java enough?"), go through the problem, what was
  tried and what was still missing, and close on one sentence that says what it all means ("A
  web app is that: a program that waits for requests and answers each one"). When two things
  are easy to mix up, they say so ("Something quite different: if nothing is waiting on that
  port…").
- **Let them touch it.** Between scenes, a small piece the student changes and watches (switch
  between the three ways and see what is still yours; change the port) teaches what a sentence
  can't: an Artifact in an `openui` block, with a brief of what changes.
- **Each sentence adds one fact.** In the hand-made course a scene's sentence is about twenty
  words, nearly always with the real code or value in it, and the next one adds something new.
  Cases are told one per sentence with what happens (`/Oferta` is not `/oferta`: `404`; the
  trailing slash: another `404`; `POST` on a `@GetMapping`: `405`).
- **Plain words.** A new word gets its meaning in a few words the first time, in brackets if
  that is shortest ("the terminal (the window where you type commands)"). Say the fact itself
  rather than a metaphor for it; no emojis. Colour marks a concept where it first appears, not
  every mention.
- **Predicting is the usual check.** "What does it show?", "what does the server answer?",
  "something's wrong: what?": the student commits to an answer about real code, then sees why.
  A wrong option's `why` names the confusion behind it.
- **A little at a time.** In a good course a text is a sentence or two, about twenty words; a
  picture or a piece of code comes with a line or two, not a paragraph. When an idea needs more,
  it is a scene or another screen, not a longer text.
- **Nothing that fills space.** No decorative progress bars, no intro that repeats the title, no
  recap that repeats the screen, no "in this lesson you will learn".

## A good screen, for reference

From a Spring Boot course, on validation. The theory says the problem with a picture the student
already knows, then the fix:

```json
{"type": "scene", "title": "Data can arrive wrong", "says": [
  "Someone fills in the sign-up form. They leave the name empty, or a two-letter password.",
  "If the method uses them as they come, the app saves data that's no good.",
  "The browser can check with `required`, but that can be skipped: the request can be sent without your page.",
  "So the server always checks. And the rules are written once, on the **DTO|violet**."],
 "visual": "The form with an empty name and the password 'ab'. Then the data goes into a database that turns red. Then a request goes round the page straight to the server. Last, the DTO card with @NotBlank and @Size stops it before the database."}
```

And its practice asks about the class's own form, one decision per item, with the reason:

```json
{"type": "sort",
 "choices": [{"id": "blank", "label": "@NotBlank"}, {"id": "size", "label": "@Size"}, {"id": "min", "label": "@Min"}],
 "items": [
   {"text": "The name is required", "answer": "blank", "why": "It's a text that can't be empty."},
   {"text": "The password has 3 to 10 letters", "answer": "size", "why": "It measures the length."},
   {"text": "At least one unit", "answer": "min", "why": "It's a number with a minimum."}]}
```
