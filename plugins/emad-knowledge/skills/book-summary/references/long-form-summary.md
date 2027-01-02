# Long-form chapter-by-chapter summary

Write this when the user asks for a detailed or chapter-by-chapter summary, or chooses it when
you ask what to do about an existing recall note. It **complements** the recall note. Do not
copy the recall note into it, and do not replace it.

## Where it goes

Ask where to store it, as in Step 1 of the skill. If the user's folder already has a summaries
folder (for example `Books/Summary/`), follow the existing layout. Name the file
`<Book title> Book Summary.md`. Link the two notes to each other: `source` in the long-form
frontmatter points at the recall note, and the recall note gets a Related link.

## Frontmatter

Same fields as the recall note, plus `source` pointing at the recall note (for example
`source: "[[Book title]]"`). Use the same tags.

## Shape

1. A short callout: what this note is, and how it was built (from research, not a word-for-word
   read of the text, so chapter attributions are close paraphrase).
2. **One heading per chapter**, in the book's order, named as the book names it. Under each:
   - the argument of the chapter in full, as nested bullets;
   - every named tactic, framework or step, spelled out;
   - the cases, studies and numbers the author uses, with names;
   - the author's own examples, told briefly.
3. **The principles or parts on one line each**: a table.
4. **Research worth knowing independently of the book**: the studies and ideas the book leans
   on, each with a one-line description. Only include ones you are sure exist.
5. **Where to be sceptical**: survivorship bias, little that is new, life-shaped examples,
   counter-arguments from other books. Be specific.
6. **Related**: links to the recall note and any other related notes.

## Rules

- Do not invent chapter titles. When sources disagree on the chapter list, say so.
- Mark attributions you are unsure of. Write "close paraphrase" instead of putting words in
  quotation marks.
- Keep quotes under about 15 words each.
- Length follows the book: a 14-chapter book is a few hundred lines, and a 3-part essay
  collection is shorter.
