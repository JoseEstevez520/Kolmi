# Kolmi Explore — what you're trying (read as a user, not as a designer)

Kolmi is the web app your class uses: the teacher and students keep shared class notes and pages
there, there's a chat that answers about the course, and practice routes. Your class has just
switched on a new screen called **Explore**. You open it from the sidebar.

## What you see and can do (described, since there are no images here)

1. **Start.** A big question, "What do you want to learn today?", and one text field. No suggestions.
   The first time, a small setup with icons only: text-first vs visual-first, overview/balanced/deep,
   concise/rich, calm/steady/fast. You can skip it.
2. **A view appears.** You type e.g. "passkeys". Within a fraction of a second the title appears with
   an empty placeholder; a quiet line says "Searching recent news · Monid" (Monid is the service
   that fetches real material from the web). Over the next ~5–20 seconds the view fills in, piece by
   piece: a short intro paragraph, a picture or diagram (real images from the web, e.g. a diagram
   from web.dev), a few blocks (steps, a small table, a chart), and small labels at the top naming
   where the material came from (e.g. "FIDO Alliance — via Monid · exa", dated Oct 2026).
   On the right there is a column with 4 related topics (e.g. "WebAuthn", "Passwords", "Phishing",
   "FIDO2"), each with a small icon for how it relates (part of / contrasts / leads to).
3. **Clicking a piece.** Click any block, related topic or selected phrase: a small bar of icons
   appears — go deeper, go beside (a related topic), compare with another view, "what if…" (changes
   one variable and redraws only that block), rewrite this block, "I know this" (dims it).
4. **A text field at the bottom**, always there. Not a chat: no bubbles, no history. Whatever you type
   changes the view (or the selected block) — the answer is always more interface, not a message.
5. **Each new view replaces the previous one in place.** Back/forward arrows move along your path.
6. **Map.** Zoom out (button, Esc, or pinch) to a map of everything you've seen: the topic split into
   regions (e.g. Standards, Security, Adoption, UX, Devices), your path as a numbered orange line,
   faint "ghost" topics you haven't opened yet. Click any node to jump back instantly.
7. **Occasionally** a tiny question sits under one block with two icon buttons (e.g. "less text /
   more text"). Answering changes that block and your preferences.
8. **Your sessions** are listed under Explore in the sidebar, so you can reopen one another day.
   Sessions are private: nothing goes into the class notes, nobody else sees them.

## Ideas the team is considering (not built). Judge them honestly, including "I wouldn't use it".
- A. While waiting, the real headlines/images found appear immediately, before the view is written.
- B. A slider on a block ("what if adoption doubled?") that redraws only that block as you drag.
- C. "Beside" opens 3–4 candidate topics with thumbnails to choose from, instead of one jump.
- D. Real numbers fetched live and drawn as a chart with date and source.
- E. Select a phrase and a mini explanation unfolds inside the paragraph.
- F. Compare two views as a table of differences.
- G. A small always-visible minimap in a corner.
- H. "Deeper" zooms out of the block you clicked, so you see where you came from.
- I. Replay your path as an animation over the map.
- J. While typing at the bottom, a faint outline of what will appear.
- Keeping things: today you can only reopen whole sessions. Nothing inside a view can be kept.
- Sources: today they're small labels at the top of the view.
- The related-topics column on the right is always there.
- Some people have mentioned a "canvas" where things you find could stay laid out.
