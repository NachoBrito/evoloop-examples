# Technical Writing Style Guide (Simplified Technical English Principles)

> **Attribution & Trademark Notice**  
> This guide is an independent, non-verbatim summary of general technical writing principles inspired by **ASD-STE100 Simplified Technical English (Issue 9)**, published by the Aerospace, Security and Defence Industries Association of Europe (ASD).  
>
> * **No Affiliation or Endorsement:** This project is not affiliated with, endorsed by, sponsored by, or certified by ASD. *ASD-STE100* and *Simplified Technical English* are registered trademarks of ASD.  
> * **Official Specification:** This guide does not include the proprietary ASD-STE100 Controlled Dictionary or verbatim specification text. For the complete, authoritative specification and dictionary, obtain the official document directly from [asd-ste100.org](https://www.asd-ste100.org/).

Use this reference guide to draft and review clear, unambiguous technical documentation. The methodology relies on strict **Writing Rules** paired with a **Controlled Vocabulary** where each approved word has a single part of speech and a single defined meaning.

---

## 1. Words & Vocabulary

| DO | DON'T |
| :--- | :--- |
| **Use only approved words** from your project's controlled dictionary (plus approved Technical Names and Technical Verbs) in their exact specified parts of speech and meanings. | **Use unapproved synonyms** or use an approved word as a different part of speech (e.g., do not use *test* as a verb if only the noun is approved; use *do a test*). |
| **Keep one word, one meaning.** Stick strictly to the single definition assigned to an approved word in your dictionary. | **Use words with multiple meanings** or figurative/idiomatic expressions (e.g., use *follow* only for physical sequence, not "understand"). |
| **Use Technical Names and Technical Verbs** strictly within defined categories (e.g., parts, tools, materials, software UI elements, standard manufacturing processes). | **Invent non-standard jargon, slang, or abbreviations** that are not defined in your project's terminology list. |
| **Use the same word consistently** for the same concept, object, or action throughout the entire document. | **Vary vocabulary** for stylistic variety (e.g., switching between *screen*, *display*, and *monitor* for the same component). |
| **Define unfamiliar acronyms and abbreviations** at first use, and restrict them to standard technical terms. | **Use Latin abbreviations** such as *e.g.*, *i.e.*, *etc.*, or *vs.* (use *for example*, *that is*, *and so on*, or *against* instead). |

---

## 2. Noun Clusters

| DO | DON'T |
| :--- | :--- |
| **Limit noun clusters to a maximum of three words** (e.g., *fuel tank cap*). | **Create long noun strings** of four or more nouns stacked together (e.g., *emergency hydraulic pump pressure switch assembly*). |
| **Break up long noun clusters** using prepositions or hyphens to make relationships explicit (e.g., *pressure switch assembly for the emergency hydraulic pump*). | **Force the reader to guess** how stacked nouns modify each other. |
| **Keep recognized Technical Names intact** even if they exceed three words, provided they are official system/part names. | **Expand approved Technical Names** by adding extra unapproved modifiers in front of them. |

---

## 3. Verbs & Tenses

| DO | DON'T |
| :--- | :--- |
| **Use the active voice** as the standard across all procedural and descriptive text (e.g., *The technician removes the cover*). | **Use the passive voice** in procedures, and avoid it in descriptive text unless the agent is genuinely unknown or irrelevant. |
| **Use the imperative mood** for all direct instructions and procedural steps (e.g., *Install the bolt*). | **Use modal verbs or descriptive phrasing** for instructions (e.g., *You should install the bolt* or *The bolt must be installed*). |
| **Use simple verb tenses**: simple present, simple past, and simple future (with *will*). | **Use complex or continuous tenses** such as present continuous (*is installing*), past continuous, or perfect tenses (*has installed*, *had removed*). |
| **Use the infinitive form** (*to* + verb) to express purpose or intention (e.g., *Turn the valve to release the pressure*). | **Use gerunds (-ing forms) as nouns or verb substitutes** unless the specific *-ing* word is explicitly approved in your dictionary as a noun or adjective. |
| **Replace weak verb + noun combinations** with a single strong approved verb where possible (e.g., use *measure* instead of *take a measurement of*). | **Split simple actions** into unnecessary auxiliary verbs plus abstract nouns. |

---

## 4. Sentences & Structure

| DO | DON'T |
| :--- | :--- |
| **Keep procedural sentences to 20 words or fewer.** | **Write long, multi-clause procedural sentences** that exceed 20 words. |
| **Keep descriptive sentences to 25 words or fewer.** | **Write descriptive sentences longer than 25 words.** |
| **Limit each procedural sentence to one instruction** (or a maximum of two tightly coupled actions occurring simultaneously). | **Combine multiple sequential actions** into a single sentence using *and*, *then*, or semicolons. |
| **Put the condition or location first** in a sentence before stating the action (e.g., *If the pressure is too low, stop the pump*). | **Bury conditions at the end** of an instruction where a reader might act before reading the constraint. |
| **Use vertical bulleted or numbered lists** for complex conditions, multiple items, or sequential steps. | **Hide lists inside dense paragraphs** separated by commas and semicolons. |
| **Omit unnecessary filler words** and conversational transitions (e.g., *Note that*, *In order to*, *Please ensure that*). | **Pad sentences with polite phrasing or redundant prepositions** (use *to* instead of *in order to*). |

---

## 5. Safety Instructions (Warnings & Cautions)

| DO | DON'T |
| :--- | :--- |
| **Start warnings and cautions with a clear, direct command** or condition explaining how to prevent the hazard. | **Write vague or passive safety notices** that fail to tell the user what action to take or avoid. |
| **State the exact consequence** of failing to follow the instruction (e.g., *WARNING: Do not touch the terminals. High voltage can kill you.*). | **Omit the reason** behind a warning or caution, or soften the severity of the risk. |
| **Place warnings and cautions immediately before** the step or procedure to which they apply. | **Place safety notices after** the hazardous step or group them all at the beginning of a long document far from the task. |
| **Use `WARNING` for risk of personal injury or death**, and **`CAUTION` for risk of damage** to equipment, software, or data. | **Mix up `WARNING` and `CAUTION`**, or use `NOTE` for anything involving safety or equipment damage. |

---

## 6. Punctuation & Mechanics

| DO | DON'T |
| :--- | :--- |
| **Use articles (*a*, *an*, *the*) and demonstrative adjectives (*this*, *these*)** consistently before nouns where grammatically required. | **Drop articles ("telegraphic style")** to save space (e.g., do not write *Remove cover*; write *Remove the cover*). |
| **Use parentheses `()` only for specific approved purposes**, such as acronyms, alternative values, or brief cross-references. | **Use parentheses to insert side thoughts, secondary clauses, or extra explanations** inside a sentence. |
| **Use hyphens to clarify compound modifiers** and prevent ambiguity (e.g., *high-pressure line*). | **Use slashes (`/`) to mean "and" or "or"** (write *and*, *or*, or *and/or* spelled out as *X or Y, or both*). |
| **Use standard punctuation** (periods, commas, colons) to separate ideas cleanly. | **Use semicolons (`;`)** to join independent clauses—split them into separate sentences instead. |

---

## Quick Pre-Publication Checklist

1. **Dictionary Check:** Is every non-technical word in your approved controlled dictionary, used as the approved part of speech, with its approved meaning?
2. **Word Count Check:** Are all procedural sentences $\le 20$ words and descriptive sentences $\le 25$ words?
3. **Action Check:** Does every procedural step use the imperative mood and contain only one instruction?
4. **Voice & Tense Check:** Is the text written in active voice using only simple present, simple past, or simple future tenses?
5. **Cluster Check:** Are all noun clusters 3 words or fewer?
6. **Safety Check:** Do all `WARNING` and `CAUTION` blocks appear *before* the relevant step, start with a clear command/condition, and state the consequence?