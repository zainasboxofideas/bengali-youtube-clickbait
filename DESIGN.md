---
name: Clickbait Labeling
description: A bilingual labeling tool drawn as a Bangladeshi board-exam OMR answer sheet.
colors:
  guide: "#c2185b"
  guide-deep: "#9c1149"
  rule: "#e7a9c2"
  rule-strong: "#c46f93"
  tint: "#fbe9f0"
  paper: "#fbf8f9"
  field: "#ffffff"
  ink: "#1c1a1e"
  ink-2: "#5f4a55"
  ink-3: "#806a76"
typography:
  display:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "30px"
    fontWeight: 600
    lineHeight: 1.3
  headline:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "22px"
    fontWeight: 600
    lineHeight: 1.5
  title:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    lineHeight: 1.4
  body-reading:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "17.5px"
    fontWeight: 400
    lineHeight: 1.95
  body:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "16px"
    fontWeight: 400
    lineHeight: 1.6
    fontFeature: "tnum"
  label:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "13px"
    fontWeight: 600
    letterSpacing: "0.02em"
  digit:
    fontFamily: "Hind Siliguri, Noto Sans Bengali, system-ui, sans-serif"
    fontSize: "18px"
    fontWeight: 600
    fontFeature: "tnum"
rounded:
  none: "0px"
  bubble: "50%"
spacing:
  xs: "6px"
  sm: "10px"
  md: "14px"
  lg: "20px"
  xl: "28px"
  section: "44px"
components:
  button-primary:
    backgroundColor: "{colors.guide}"
    textColor: "{colors.field}"
    rounded: "{rounded.none}"
    padding: "10px 18px"
  button-primary-hover:
    backgroundColor: "{colors.guide-deep}"
  button-secondary:
    backgroundColor: "{colors.field}"
    textColor: "{colors.guide}"
    rounded: "{rounded.none}"
    padding: "10px 18px"
  button-secondary-hover:
    backgroundColor: "{colors.tint}"
  button-quiet:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink-2}"
    rounded: "{rounded.none}"
    padding: "4px 11px"
  input-field:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
    padding: "9px 12px"
  answer-bubble:
    backgroundColor: "{colors.field}"
    rounded: "{rounded.bubble}"
    size: "38px"
  answer-bubble-marked:
    backgroundColor: "{colors.ink}"
    rounded: "{rounded.bubble}"
    size: "38px"
  digit-box:
    backgroundColor: "{colors.field}"
    textColor: "{colors.ink}"
    typography: "{typography.digit}"
    rounded: "{rounded.none}"
    width: "26px"
    height: "34px"
  table-head:
    backgroundColor: "{colors.tint}"
    textColor: "{colors.guide}"
    typography: "{typography.label}"
    padding: "10px 10px"
---

# Design System: Clickbait Labeling

## Overview

**Creative North Star: "The OMR Answer Sheet"**

Every page is a printed answer sheet from a Bangladeshi board exam. The sheet's guide print is one magenta ink: every rule, outline, field caption, table head and link is printed in it. Black ink belongs only to the person filling the sheet: a filled bubble, a typed name, the digits in a count box, the text they are judging. The interface never mixes those two roles, so a glance tells you what the form asks and what someone has answered.

The surface is flat paper used for hours: a cool pink-white ground, white field boxes ruled in magenta, square corners everywhere except the round bubbles a pencil fills. Density is a form's density, not a dashboard's: content sits inside ruled boxes, counts sit in boxed digits like a roll number, and progress is a strip of answer bubbles. There is one light theme, on purpose; it is paper.

Bengali is first-class: one family (Hind Siliguri) sets both scripts, Bengali leads, and English follows in a lighter, smaller voice. Reading text gets generous leading because Bengali conjuncts need it.

**Key Characteristics:**
- Two inks only: magenta guide print (#c2185b) and black marking ink (#1c1a1e) on paper.
- Square corners; round only where the sheet has a bubble.
- 1.5px guide rules for outlines, 1px light rules (#e7a9c2) between rows; 2px for the header rule and the decision band.
- Counts in boxed digits; progress as a bubble strip.
- Selection shown only by ink fill; both answers are drawn identically until marked.
- Flat: no drop shadows on surfaces.

## Colors

A two-ink palette on paper: magenta prints the form, near-black marks the answer, and a pale wash of magenta is the only tint.

### Primary
- **Guide Magenta** (`guide`): the printed ink of the sheet. Outlines of every panel and field box, the 2px header rule, field captions, table header text, links, primary button fill, bubble outlines, the focus ring.
- **Pressed Magenta** (`guide-deep`): hover and pressed state of magenta things (primary button, links). Never a second accent.

### Neutral
- **Light Guide Rule** (`rule`): the faint printed rules between table rows, inside the rule-key grid and under the panel heads. Decorative separation only (1.94:1 on white); never a control boundary.
- **Control Rule** (`rule-strong`): the resting outline of text inputs, quiet and stop buttons, and the write-in underline of name fields (4.4:1 on white, above the 3:1 boundary minimum).
- **Guide Wash** (`tint`): guide ink at low strength. Table head fill, hover fill on outlined controls, text selection, the 3px input focus halo, inline code.
- **Sheet Paper** (`paper`): page ground, the sticky header, the decision band's surround, the transcript toggle.
- **Field White** (`field`): inside every ruled box (answer box, fields row, tables, decision band, rubric card) and on light-on-magenta text.
- **Marking Ink** (`ink`): what a person marks or reads as content. Body text, filled bubbles, digits in boxes, the labeled share of the pool bar, the toast, the "good" examiner's mark.
- **Faded Ink** (`ink-2`): secondary text, notes, the English half of bilingual labels in headings.
- **Pencil Grey** (`ink-3`): captions, AI disclosure note, closed-link rows, placeholder text, mobile card labels (4.69:1 on paper).

### Named Rules
**The Two Inks Rule.** Magenta is the form; ink is the answer. Anything the system prints (rules, captions, outlines, headers) is magenta; anything a person supplies or judges is ink. Never fill a selected state with magenta.

**The Equal Choices Rule.** Answer options are drawn identically (same outline, size, weight, position weight) until one is marked. No color, order emphasis, or default selection may suggest an answer.

## Typography

**Display Font:** Hind Siliguri (with Noto Sans Bengali, system-ui)
**Body Font:** Hind Siliguri
**Label/Mono Font:** Hind Siliguri, weight 600, with tabular figures

**Character:** One humanist family for both scripts, so Bengali and Latin share a baseline and weight. Hierarchy comes from size and weight (400 to 700), never from a second face. Tabular figures are on globally so counts line up in boxes and tables.

### Hierarchy
- **Display** (600, 30px, 1.3): the rubric page title, in guide magenta; state-card headings run at 24px.
- **Headline** (600, 22px, 1.5): the video title being judged (20px under 480px); the decision question runs at 21px/1.35.
- **Title** (600, 18-19px): brand mark (700, 18px, magenta), section and form headings on admin.
- **Body Reading** (400, 17.5px, 1.95): the AI summary and the rubric body (17px, 1.75, max 70ch). The transcript is 15.5px/1.85 in faded ink.
- **Body** (400, 16px, 1.6): default text; table cells at 14.5px.
- **Label** (600, 13px, 0.02em): field captions in magenta, table heads, the AI tag. Sentence case, never uppercase.
- **Digit** (600, 18px; 26px large, 30px for agreement figures): numbers inside boxed-digit fields.

### Named Rules
**The Bengali Leads Rule.** Bilingual labels put Bengali first at full weight; the English gloss follows in a lighter weight (400-500), smaller size, and faded or pencil ink. On narrow screens the English gloss is the first thing to hide, never the Bengali.

**The Room for Conjuncts Rule.** Bengali reading text never runs tighter than 1.5 line height; long-form reading sits at 1.75 to 1.95.

## Layout

A centered sheet (max 1280px; admin widens to 1440px) with a fluid gutter of clamp(16px, 4vw, 48px), respecting safe-area insets. The header is sticky at 64px minimum with a 2px magenta rule beneath it.

The labeling sheet is a two-column grid, 4fr : 7fr, with a 28px gap: thumbnail, title, link and rule key on the left; the answer box on the right, sized to fill the viewport (max(440px, 100vh minus header minus 230px)) so its summary and transcript scroll internally. The decision band is fixed to the bottom, full width inside the wrap, and the page reserves 168px of bottom padding for it.

Admin stacks: a three-cell fields row (1.6fr 1fr 1fr) of guide-ruled cells, two link forms in a 1fr 1fr grid with 32px gap, then table sections 44px apart.

Breakpoints: at 920px the labeling sheet collapses to one column (columns flatten so the rule key moves below the answer box), the decision band becomes a two-column grid with the question and Submit spanning, and English glosses hide. At 1000px and 560px the admin fields row steps to 2 and 1 columns. At 640px tables become stacked cards with labels drawn from data attributes, and the rubric card goes full-bleed. At 480px the rule key goes single-column and digit boxes shrink.

Spacing is a form's rhythm rather than a strict scale: 6, 10, 14, 20 and 28px recur for gaps and panel padding, with 44px between admin sections.

## Elevation & Depth

Flat. Depth is printed, not lifted: panels are separated from the paper by a white fill and a magenta outline, and the sticky header and fixed decision band sit on opaque paper with no shadow. The only box-shadows are state marks: the inset ink fill that animates a bubble from empty to marked, the 3px guide-wash halo on a focused input, and the 2px underline on the inline name field.

### Named Rules
**The Printed Depth Rule.** Separation comes from rules and fills, never drop shadows. If something needs to stand out, give it a heavier guide rule (2px), not elevation.

## Shapes

Square corners throughout (0 radius on buttons, inputs, panels, tables, badges, the toast). Round is reserved for marks a pencil makes: answer bubbles, progress bubbles, link-status dots, and the pill-shaped examiner's mark around a quality figure. Outline weights are a fixed set: 1.5px for every guide-ruled box and control, 1px for inner row rules, 2px for the header rule, the decision band, and the primary bubble outline. Dashed 1.5px magenta marks a notice or a rubric callout.

## Components

### Buttons
Printed, square and firm.
- **Shape:** square (0 radius), 1.5px outline.
- **Primary:** magenta fill, white text, weight 600, 10px 18px padding. Submit is the large size (14px 24px, 17px text, min 168px wide) and carries a keyboard hint.
- **Secondary (default):** white fill, magenta outline and text; hover fills with guide wash.
- **Quiet:** control-rule outline, faded ink text; hover takes the magenta outline and text. A stop variant keeps magenta text on a control-rule outline.
- **Small:** 4px 11px, 14px text, used for row actions in tables.
- **Hover / Focus:** 150ms color transitions; primary hover goes to pressed magenta. Focus is a 2px magenta outline offset 2px. Disabled is 40% opacity.

### Inputs / Fields
- **Style:** square, white fill, 1.5px control-rule stroke, 9px 12px padding; hover and focus take the magenta stroke, focus adds a 3px guide-wash halo.
- **Inline name field:** in admin tables, an underline-only field (1.5px control rule) in ink weight 600; focus draws a 2px magenta underline, and a save flashes the underline to ink for 900ms.

### Cards / Containers
- **Corner Style:** square.
- **Background:** field white on paper.
- **Shadow Strategy:** none (see Elevation & Depth).
- **Border:** 1.5px guide magenta (answer box, fields row, table wrap, rubric card, state card); 1px light rules for internal divisions.
- **Internal Padding:** 14-22px for heads and cells; 36px 44px for the rubric reading card.

### Navigation
A sticky sheet header on paper with a 2px magenta rule beneath it. The brand is the sheet's printed title in magenta (700, 18px) with an English or Bengali gloss after it. Header links are magenta, weight 600, with a 14px square-capped external-link icon drawn inline as SVG. No tabs or menus.

### Answer Bubbles (signature)
The decision is made by filling one of two 38px circles (32px on mobile) with a 2px magenta outline and a white fill. Marking animates an inset ink fill to solid (320ms, cubic-bezier(.16,1,.3,1)) and turns the outline to ink. Hover washes the empty bubble with guide tint. The native radio is visually hidden; focus-visible draws a magenta ring offset 3px. Each option shows its Bengali label at 19px/600 and an English gloss with its key (1 / 0).

### Boxed-Digit Field (signature)
Counts render one digit per box, like a roll-number field: 26 by 34px boxes (34 by 46px large) with a 1.5px magenta outline, white fill, 3px gaps, digits in ink at weight 600. A magenta field caption sits beside or above it.

### Bubble Progress Strip
Progress through the batch is a row of 13px bubbles (10px under 480px) with 5px gaps, magenta-outlined when empty and ink-filled when done. Link status in admin tables reuses the same mark at 12px.

### Decision Band
Fixed to the bottom: a white panel with a 2px magenta outline holding the question, the two answer bubbles, and Submit, with a footer line in pencil grey. Under 920px it becomes a two-column grid with the question and Submit spanning both columns.

### Examiner's Marks
Quality figures in admin tables are marked the way an examiner marks a script: a figure at or above threshold is filled solid in ink with white text; a figure that needs a look gets a drawn 1.5px ink ring. Both are pill-shaped.

### Data Tables
Inside a 1.5px magenta-outlined wrap; head row in guide wash with magenta 13px/600 text and a 1.5px magenta rule below; rows separated by 1px light rules; numbers right-aligned in tabular figures. Under 640px each row becomes a two-column card with field names from data labels.

## Do's and Don'ts

### Do:
- **Do** print every structural element (outline, rule, caption, table head, link) in guide magenta (#c2185b) and reserve ink (#1c1a1e) for what a person marks or reads.
- **Do** show selection only by ink fill, and draw every answer option identically until it is marked.
- **Do** use 1.5px guide rules for boxes and controls, 1px light rules (#e7a9c2) inside them, and 2px only for the header rule and the decision band.
- **Do** put counts in boxed digits and progress in bubbles, with tabular figures.
- **Do** set Bengali first, at full weight, with the English gloss lighter and smaller after it.
- **Do** keep Bengali reading text at 1.75 to 1.95 line height.
- **Do** draw icons as inline SVG with square line caps, 14px, in currentColor.

### Don't:
- **Don't** round corners on boxes, buttons, inputs or panels; round is for bubbles and marks only.
- **Don't** use drop shadows to separate surfaces; use a fill and a guide rule.
- **Don't** introduce a second accent hue or a status color palette; quality is shown with ink fill and ink rings.
- **Don't** fill a selected or active state with magenta; magenta is the printed form, not the answer.
- **Don't** add a dark theme; the sheet is paper.
- **Don't** use a second typeface; hierarchy comes from Hind Siliguri's size and weight.
