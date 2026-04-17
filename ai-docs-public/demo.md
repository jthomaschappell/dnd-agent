# D&D Dungeon Master Agent — Demo Script
## Live Demo Walkthrough (Human-Read)

**Format:** One presenter reads the DM/narrator lines aloud. A second person (or the same presenter) reads the Player lines. Tool call outputs appear on-screen as the agent "thinks."

**Estimated runtime:** 8–10 minutes

---

### OPENING (Presenter speaks to audience)

> "What we've built is a Dungeon Master agent that can run a real D&D 5e session. It uses LangChain to orchestrate four moving pieces: a game state it maintains in memory, tool calls for dice rolls and math so it can never cheat or hallucinate a number, a Tavily web search for live rules lookups, and a RAG pipeline backed by the D&D 5e System Reference Document. Let me show you what that actually looks like in practice."

---

### SCENE 1 — Setting the Scene (RAG in action)

**[PLAYER types:]**
> "We enter the old dungeon. I want to investigate the room."

**[Screen shows agent thinking — RAG query fires:]**
```
→ query_rules("investigation check dungeon passive perception")
  Retrieved: SRD chunk — "Investigation vs. Perception: Investigation is used when...
             actively searching. Passive Perception is used when..."
```

**[DM responds:]**
> "The torchlight flickers as you step into the chamber. Stone sarcophagi line the walls, their lids carved with the faces of forgotten kings. Roll Investigation if you want to actively search — or tell me what you're looking for."

**[Presenter notes to audience:]**
> "Notice it pulled the distinction between Investigation and Perception from the SRD automatically. It didn't guess — it retrieved."

---

### SCENE 2 — Skill Check (Calculator + Dice tools)

**[PLAYER types:]**
> "I roll Investigation. I got a 14 on the die. My INT modifier is +2."

**[Screen shows agent thinking:]**
```
→ calculator("14 + 2")
  Result: 16
→ update_game_state("story_so_far", "Player rolled Investigation 16 in entry chamber")
```

**[DM responds:]**
> "16 — sharp eyes. Behind the third sarcophagus, you spot a faint outline in the dust: a trap door, barely wider than your shoulders. It hasn't been opened in years."

---

### SCENE 3 — Combat Begins (Dice + State tools)

**[PLAYER types:]**
> "I kick open the trap door and drop in. What's down there?"

**[DM responds:]**
> "You land hard on a dirt floor. A pair of glowing yellow eyes snap open in the darkness. A goblin scrambles to its feet — small, quick, and furious. Roll for initiative."

**[PLAYER types:]**
> "Initiative! I roll a 12. My DEX modifier is +3."

**[Screen shows agent thinking:]**
```
→ roll_dice(20, 1)
  Result: { rolls: [7], total: 7 }
→ calculator("7 + 1")   ← goblin DEX modifier
  Result: 8
→ calculator("12 + 3")   ← player total
  Result: 15
→ update_game_state("combat_active", true)
→ update_game_state("initiative_order", ["Player: 15", "Goblin: 8"])
→ update_game_state("enemy", { name: "Goblin", hp: 7, max_hp: 7, ac: 15 })
```

**[DM responds:]**
> "You move first. The goblin lunges for a rusty blade on the floor, but you're already raising your weapon. It's your turn — what do you do?"

**[Presenter notes to audience:]**
> "Every number you just saw — the goblin's initiative, its HP, its AC — came from tool calls and state writes. The agent never invented any of it."

---

### SCENE 4 — Attack Resolution (Full combat loop)

**[PLAYER types:]**
> "I attack the goblin with my longsword. I rolled an 18 to hit."

**[Screen shows agent thinking:]**
```
→ get_game_state()
  { enemy: { name: "Goblin", hp: 7, ac: 15 }, player: { attack_bonus: 5, damage_die: 8, damage_bonus: 3 } }
→ calculator("18 + 5")
  Result: 23  ← attack roll vs. AC 15 → HIT
→ roll_dice(8, 1)
  Result: { rolls: [6], total: 6 }
→ calculator("6 + 3")
  Result: 9
→ update_game_state("enemy.hp", -2)   ← 7 - 9 = below 0 → enemy defeated
```

**[DM responds:]**
> "23 easily clears the goblin's guard. Your blade bites deep — 9 points of damage. The creature lets out a wet shriek and collapses. The room goes quiet. On its belt, you notice a small leather satchel. Could be the one the merchant mentioned."

---

### SCENE 5 — Rules Edge Case (Tavily web search)

**[PLAYER types:]**
> "Can I use my bonus action to hide after that attack? I have the Skulker feat."

**[Screen shows agent thinking:]**
```
→ query_rules("Skulker feat bonus action hide")
  Retrieved: SRD chunk — "Hide action... bonus action... Cunning Action..."
  [RAG result does not cover Skulker feat interaction specifically]
→ web_search("Skulker feat hide bonus action 5e ruling")
  Tavily result: "Sage Advice 2019: Skulker allows hiding when lightly obscured,
                  but does not itself grant a bonus action to Hide..."
```

**[DM responds:]**
> "Great question — and this one needed a Sage Advice check. Skulker lets you hide when you'd normally be blocked by light obscurement, but it doesn't grant you a bonus action to do so. You'd still need Cunning Action or another source for the bonus action. What you *can* do is use your full action to Hide if you want to set up a sneak attack next round."

**[Presenter notes to audience:]**
> "That ruling wasn't in our RAG corpus. The agent fell back to Tavily, pulled the Sage Advice clarification, and cited it in the response. A human DM would have had to remember that from a 2019 tweet."

---

### CLOSING (Presenter speaks to audience)

> "What you just saw is the full loop: RAG for grounded rules knowledge, dice tools so nothing is fabricated, a calculator for every arithmetic step, web search for the long tail of edge cases, and persistent state so the goblin's HP is real and tracked. The agent ran the entire encounter without inventing a single number. That's the foundation — from here we can add spellcasting, multi-player initiative, and persistent campaign saves. Questions?"

---

*End of demo script.*
