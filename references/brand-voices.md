# Brand Voices — Visual + Verbal Specs Per Brand

Every Learner Pack renders in a specific brand's voice. This file gives each supported brand's colors, type, voice and the line added to its prompts.

For richer brand treatment, also consult the corresponding branding skill (`techy-surgeon-branding`, `duke-health-branding`, `revelai-modern-enterprise`, `revelai-branding`).

---

## Techy Surgeon

**Colors:** violet `#7b32cc`, deep violet `#2a1470`, ink `#17104a`, blue `#2c55e6`, green `#1f8a68`, coral `#ff7a6b`, gold `#f4b52a`, white background. No beige or cream backgrounds.

**Typography:** Space Grotesk for headings and Source Sans 3 for text. Embed fonts for offline use, or fall back to system fonts.

**Voice:** An academic surgeon and builder speaking to clinicians, operators and policy leaders. Analytical, warm and direct. Short sentences, real numbers with sources, no dramatic openings.

**Line for each format:** "Voice: analytical and direct."

---

## Duke Health

**Colors (CSS variables):**
```css
--duke-blue: #012169;
--duke-royal: #00539B;
--duke-blue-light: #0577B1;
--duke-gray: #333333;
--duke-warm-gray: #988675;
--cream: #F5F2EA;
```

**Typography:** The Sans (if available; fallback to Source Sans Pro) + serif display (Georgia or Playfair Display fallback).

**Header gradient:** `linear-gradient(135deg, #012169, #00539B)`

**Voice card:**
- **Who:** "Faculty at Duke Health and the Margolis Institute for Health Policy — academic clinicians, health services researchers, and policy analysts."
- **Tone:** "Rigorous, evidence-based, academically grounded. Systems thinking with health policy depth. Careful with claims; careful with caveats."
- **Signature move:** "Connect local evidence and delivery science to national policy debates, and vice versa."
- **Avoid:** "Advocacy without evidence. Sales register. Overclaiming impact."

**Line for each format:** "Voice: Duke Health — academic, rigorous, policy-grounded."

---

## RevelAi Modern Enterprise

**Colors (CSS variables):**
```css
--deep-purple: #4B2E83;
--purple: #6B46C1;
--purple-light: #9F7AEA;
--purple-pale: #EDE7F6;
--charcoal: #1F2937;
--sparkle-cyan: #22D3EE;
--cream: #FAFAF9;
```

**Typography:** Inter (sans, both display and body) + JetBrains Mono (prompt text). Crisp, modern SaaS register.

**Header gradient:** `linear-gradient(135deg, #4B2E83, #6B46C1)`

**Voice card:**
- **Who:** "RevelAi Health — an enterprise healthcare AI platform for MSK care coordination, value-based care, and clinical workflow automation. Speaking to health system operators, VBC finance leaders, and strategic decision-makers."
- **Tone:** "Enterprise-grade, operator-focused, product-forward. Clear, confident, substantive. Peer-to-peer with sophisticated buyers."
- **Signature move:** "Connect policy or market dynamics to specific operational and product implications at the health system level."
- **Avoid:** "Sales energy. Vague capability claims. Jargon without substance."

**Line for each format:** "Voice: RevelAi Modern Enterprise — operator-focused, enterprise-grade, product-forward."

---

## Generic / Custom Brand

If the user specifies a brand not in this reference, ask for:
1. Two to four brand colors (primary dark, primary accent, pale/highlight, background)
2. Typography pairing
3. A 3-4 line voice description (who / tone / signature move / avoid)
4. A one-line voice instruction for prompts

Fall back gracefully — a Pack with a generic dark-blue + neutral-gray palette and a clean Inter stack still produces a usable artifact.

## Using a brand in a pack

Put colors and fonts in `theme.css` in pack.json: `main`, `deep`, `ink`, `soft`, `link`, `accent`, `line`, `tint`, `body`, `display`. White text must be readable on `main` and `deep`. Put the voice line in `formats`. With no brand, use the sample pack's plain blue theme.
