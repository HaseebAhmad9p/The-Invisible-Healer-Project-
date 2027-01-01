# The Invisible Healer — landing page copy

Implementation status: implemented in `chatbot-frontend/src/pages/Landing.tsx` with scoped `Landing.css`. Copy was shortened and adapted to the inspected Opsyra marketplace reference. The implemented hero is “Turn health questions into clearer understanding.”

Reference: https://framer.com/projects/Opsyra-copy--36Ai3N3q3y1184paNCEU-fvvP1?node=augiA20Il

Accessible design reference: https://www.framer.com/marketplace/templates/opsyra/ (four marketplace screenshots inspected). Public demo linked by the listing: https://opsayra.framer.website/.

## Navigation

The Invisible Healer · About · How it works · Features · FAQs · Log in · Get Started

Primary CTA destination: `/chat`. The current local runtime automatically starts a server-owned guest session for signed-out visitors. Existing signed-in users continue with their own account. Section navigation stays on the landing page. The landing layout is full width with a hero at least as tall as the available initial viewport.

## Hero

Eyebrow: Your space for clearer health conversations

Headline: Understand what you're feeling. Take your next step with clarity.

Description: The Invisible Healer helps you explore health concerns through thoughtful questions and source-backed information. Share what's on your mind, move through one question at a time, and bring a clearer picture to your next conversation with a healthcare professional.

Primary button: Get Started

Secondary button: See how it works

Supporting line: Guided questions. Plain-language explanations. Your own pace.

## About

Eyebrow: Meet The Invisible Healer

Headline: A little more understanding, one conversation at a time.

Body: Health questions can be difficult to put into words. The Invisible Healer gives you a place to start. Tell us about a symptom or a condition, and a guided conversation helps you organise the details that matter: what you've noticed, your health background, and the questions you want to explore.

Body: For educational questions, the AI assistant draws on the platform's source library and includes references when available. At the end of a guided interview, you can explore relevant documented options and discuss them with a qualified healthcare professional.

## How it works

1. **Share your concern.** Describe a symptom or condition in your own words, or ask an educational health question.
2. **Take it one question at a time.** A guided interview asks 10–20 focused questions about your concern and relevant background. Your answers are saved so you can return to the conversation.
3. **Explore the information.** Review options from the source library that relate to your confirmed answers, with references to help you discuss them with a healthcare professional.

## Features

- **A conversation with direction.** Focused prompts help you organise your thoughts without facing a long form all at once.
- **Answers grounded in sources.** Explore plain-language explanations supported by the platform's health information library, with citations when available.
- **Your history, in one place.** Return to saved conversations and pick up a guided interview where you left off.
- **Context beyond a single symptom.** Questions consider related symptoms and relevant health history to build a clearer account of your concern.
- **Explore the library.** Browse the available health issue, symptom and product information alongside your conversation.
- **Prepare for professional care.** Use your answers and source references to prepare questions for a clinician or pharmacist.

## Example conversation

Label: Example guided interview

Visitor: I have diabetes and want to understand my symptoms.

Assistant: Let's take this one question at a time. What age group are you in?

Supporting caption: A guided starting point for organising your concerns.

## Frequently asked questions

**What is The Invisible Healer?**

It is a health guidance platform that combines guided interviews, educational AI answers and a searchable source library to help you understand information and organise your concerns.

**How do I begin?**

Choose Get Started to open your chat directly, then share a symptom, condition or educational question. You can also sign in with an existing account.

**How many questions will I answer?**

A guided symptom or condition interview contains 10–20 questions, presented one at a time. The exact questions depend on your concern and the available source material.

**Can I come back later?**

Guest conversations are available in the same browser while the session remains active. Clearing cookies, signing out or session expiry loses access to guest history. Account users can return through sign-in; guest history is not merged into an account.

**Where does the information come from?**

The platform uses its supplied health documents and structured content library. AI answers include citations when available so you can review the source material.

**Does it diagnose conditions or prescribe treatment?**

No. The Invisible Healer provides educational information and helps you collect relevant details. Documented product or remedy options require review with a qualified healthcare professional before use.

## Closing call to action

Headline: Start with what's on your mind.

Description: You don't need to have every answer. Begin with one concern, and take the next question at your own pace.

Button: Get Started

## Footer

The Invisible Healer

Thoughtful questions. Clearer understanding.

Educational information only. The Invisible Healer does not provide a diagnosis or replace professional medical care. For a medical emergency, contact your local emergency service.

Copyright: use the current year at render time.

## Implementation checks

- Inspect the Framer reference before choosing layout, typography, colours, imagery or animation.
- Keep the key and all API requests server-side; this page requires no new backend integration.
- Preserve server-owned chat identity and ownership; use automatic local guest entry for the chat page and retain account sign-in and protected account routes.
- Use semantic headings, visible keyboard focus, accessible navigation, responsive layouts and reduced-motion support.
- Do not add invented testimonials, user counts, clinical endorsements, treatment outcomes or privacy certifications.
- Validate the production frontend build and check desktop/mobile layouts and CTA navigation once the design is implemented.
