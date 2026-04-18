# Design System Document: The Alchemist’s Ledger

 

## 1. Overview & Creative North Star

The Creative North Star for this design system is **"The Alchemist’s Ledger."** 

 

This is not a dusty, static relic, but a living, breathing digital artifact. It represents the intersection of ancient arcane wisdom and precision engineering. While traditional tabletop design often relies on heavy skuomorphism, this system breaks the "template" look by using high-contrast editorial typography, intentional asymmetry, and "magical" depth. We are building a UI that feels like it was etched into obsidian and powered by inner light, prioritizing the dense data of 5e mechanics while maintaining a deeply immersive, premium atmosphere.

 

## 2. Colors

Our palette is rooted in the dark, atmospheric tones of a midnight ritual, punctuated by the warmth of gold and the intensity of blood-red magics.

 

*   **Primary Roles (#ffb4ab, #8e1616):** These burgundy and rose tones represent the "Pulse." Use these for critical actions, health-related data, and high-energy magical states.

*   **Tertiary Roles (#e9c349, #cca730):** Our "Divine Gold." These are reserved for legendary items, rare achievements, and moments of high importance.

*   **Neutral Roles (#131313, #e5e2e1):** The "Obsidian" and "Vellum." These provide the foundation for readability against the dark atmosphere.

 

### The "No-Line" Rule

Standard 1px borders are strictly prohibited for sectioning content. To define boundaries, you must use **background color shifts**. For example, a `surface-container-low` section should sit on a `surface` background to create a natural, architectural break. Boundaries are felt through tonal transitions, not drawn with lines.

 

### Surface Hierarchy & Nesting

Treat the UI as a series of physical layers. Use the `surface-container` tiers (Lowest to Highest) to define importance:

*   **Surface-container-lowest:** The base "tabletop."

*   **Surface-container-high:** A focused "scroll" or "ledger page" resting on the table.

*   **Surface-container-highest:** An active, interactive magical element.

 

### The "Glass & Gradient" Rule

To elevate the "Modern Fantasy" feel, use **Glassmorphism** for floating elements. Apply `surface` colors at 60-80% opacity with a heavy `backdrop-blur` (16px+). For main CTAs, use a subtle radial gradient transitioning from `primary` to `primary-container` to simulate a glowing ember effect.

 

## 3. Typography

Typography is the voice of the system. We blend the authority of the past with the clarity of the future.

 

*   **Display & Headline (Noto Serif):** The "Ancient Voice." Use these for epic storytelling and major page headers. The high contrast and sharp serifs evoke the feeling of a premium editorial magazine.

*   **Title & Body (Manrope):** The "Modern Scribe." This sans-serif provides the technical precision needed for complex stat blocks and spell descriptions. It ensures that 5e data is parsed effortlessly.

*   **Labels (Inter):** The "Technical Footnote." Used for the smallest data points where legibility is non-negotiable.

 

**Intentional Asymmetry:** Don't feel trapped by center alignment. Use large `display-lg` type off-center to create a dynamic, "unfolding" feel to the layout.

 

## 4. Elevation & Depth

Depth in this system is achieved through **Tonal Layering** and "Inner Light" rather than traditional drop shadows.

 

*   **The Layering Principle:** Stack surfaces from `lowest` (background) to `highest` (top-level interaction). This creates a soft, natural lift that feels like stacked sheets of fine parchment or heavy stone.

*   **Ambient Shadows:** When an element must "float" (like a context menu), use an extra-diffused shadow. 

    *   *Value:* 0px 12px 32px

    *   *Color:* Use a 10% opacity version of the `primary` or `tertiary` color to simulate a "magical glow" rather than a grey shadow.

*   **The Ghost Border:** If a container requires a border for accessibility, use the `outline-variant` at 15% opacity. It should be a "whisper" of a line, barely felt.

*   **Magical Glows:** Use `surface-tint` with a low-opacity outer glow (blur) to indicate active magical effects or selected states.

 

## 5. Components

 

### Buttons

*   **Primary:** A solid fill of `primary-container` with `on-primary-container` text. Use the `md` (0.375rem) roundedness. Add a subtle 1px "inner glow" using a lighter primary tint on the top edge.

*   **Tertiary (Gold):** Reserved for "Level Up" or "Claim" actions. Uses the `tertiary` token.

*   **Ghost:** No background, `primary` text. Upon hover, the background fades into `surface-container-high`.

 

### Chips (Tags/Attributes)

*   Used for damage types (Fire, Radiant) or spell schools.

*   **Style:** `surface-container-highest` background with a `sm` (0.125rem) radius to feel like small, cut gemstones.

 

### Input Fields

*   **Static State:** A simple `surface-container-low` fill with a bottom-only `outline-variant` (the "Ghost Border").

*   **Focus State:** The bottom border transforms into a `primary` glow, and the background shifts to `surface-container-high`.

 

### Cards & Lists

*   **No Dividers:** Prohibit the use of horizontal lines. 

*   **The Spacing Rule:** Use vertical white space from the spacing scale or a subtle shift from `surface-container-low` to `surface-container-lowest` to separate items in a list.

*   **Ornate Accents:** In the corners of high-level cards (e.g., a Boss Monster stat block), use a 10% opacity `tertiary` (Gold) SVG ornament to anchor the design.

 

### Tooltips (The Arcane Whisper)

*   Background: `surface-container-highest` with 90% opacity and `backdrop-blur`.

*   Border: A 1px `tertiary-fixed-dim` (Gold) border at 20% opacity.

*   Text: `label-md` for quick reference.

 

## 6. Do's and Don'ts

 

### Do

*   **Do** use overlapping elements. A character portrait slightly overlapping a card boundary creates a high-end, custom feel.

*   **Do** use `tertiary` (Gold) sparingly. It is a reward, not a utility color.

*   **Do** prioritize `manrope` for any text longer than two sentences to maintain readability.

*   **Do** use the `full` roundedness for progress bars to make them feel like "vials" of liquid magic.

 

### Don't

*   **Don't** use 100% white. Use `on-surface` (#e5e2e1) to keep the "Vellum" feel and reduce eye strain.

*   **Don't** use default 1px solid borders to wrap sections. Let the background tones do the work.

*   **Don't** use bright, neon colors. Magic in this system is "atmospheric"—think glowing coals, not neon signs.

*   **Don't** crowd the data. Even if the 5e rules are complex, use the "Surface Hierarchy" to break information into digestible "nested" chunks.