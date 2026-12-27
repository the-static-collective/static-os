import { describe, expect, test } from "bun:test";
import {
  buildPlaytableBlock,
  buildPlaytableCards,
  createPlaytableActivation,
  dealPlaytable,
  parsePlaytableContext,
} from "./playtable";

const cards = buildPlaytableCards({
  focus: { id: "focus-1", title: "Golden Promise" },
  activeIdeas: [
    { id: "idea-1", title: "Lantern Song", level: "idea" },
    { id: "idea-2", title: "Garden Door", level: "idea" },
  ],
  authority: {
    projectId: "golden-promise",
    canonOwner: "Paula",
    focus: "Golden Promise",
    items: [
      {
        id: "source-1",
        state: "source",
        scope: "golden-promise/story",
        text: "The lantern reveals what is actually there.",
        source: "STORY-BIBLE-001.md",
      },
      {
        id: "held-1",
        state: "held",
        scope: "golden-promise/story",
        text: "Do not settle the lantern as a mechanical truth detector.",
        source: "STORY-BIBLE-001.md",
      },
      {
        id: "proposed-1",
        state: "proposed",
        scope: "golden-promise/adaptation",
        text: "The room might become a threshold.",
      },
    ],
  },
});

describe("Paula Playtable", () => {
  test("the same seed and birthday produce the same hand", () => {
    const options = {
      seed: "crazy-slots-001",
      birthday: "2026-09-25T12:46:00-05:00",
      count: 4,
      pinId: "focus:focus-1",
    };

    expect(dealPlaytable(cards, options)).toEqual(dealPlaytable(cards, options));
  });

  test("structural relations stay descriptive and unadmitted", () => {
    const hand = dealPlaytable(cards, {
      seed: "structural-001",
      birthday: "2026-09-25T12:46:00-05:00",
      count: cards.length,
    });

    expect(hand.authority).toBe("none");
    expect(hand.admission).toBe("none");
    expect(hand.adjacencies.every((edge) => edge.status === "proposal")).toBe(true);
    expect(hand.adjacencies.every((edge) => edge.authority === "none")).toBe(true);
    expect(
      hand.adjacencies.every((edge) =>
        ["same-source", "same-scope", "authority-contrast", "madd-clown"].includes(
          edge.relationType,
        ),
      ),
    ).toBe(true);
  });

  test("activation records new relevance without changing earlier authority", () => {
    const hand = dealPlaytable(cards, {
      seed: "wake-up-001",
      birthday: "2026-09-25T12:46:00-05:00",
      count: cards.length,
    });
    const authorityCard = hand.cards.find((card) => card.authorityState);
    expect(authorityCard).toBeTruthy();

    const activation = createPlaytableActivation(
      hand,
      authorityCard!.id,
      "2026-09-25T12:47:00-05:00",
    );

    expect(activation.priorAuthorityState).toBe(authorityCard!.authorityState);
    expect(activation.authorityChange).toBe("none");
    expect(activation.admission).toBe("none");
    expect(activation.notice).toContain("does not rewrite");
  });

  test("prompt block states the non-retcon laws", () => {
    const hand = dealPlaytable(cards, {
      seed: "prompt-001",
      birthday: "2026-09-25T12:46:00-05:00",
      count: 3,
    });
    const context = { hand, activations: [] };
    const block = buildPlaytableBlock(context);

    expect(block).toContain("ARRANGEMENT != SEQUENCE");
    expect(block).toContain("ADJACENCY != ANCESTRY");
    expect(block).toContain("ACTIVATED NOW != SECRETLY IMPORTANT THEN");
    expect(parsePlaytableContext(JSON.stringify(context))).toEqual(context);
  });
});
