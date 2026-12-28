import type {
  StoryAuthoritySlice,
  StoryAuthorityState,
} from "./story-authority";

export type PlaytableCardOrigin = "focus" | "story-authority" | "workspace-idea";

export interface PlaytableCard {
  id: string;
  label: string;
  text: string;
  origin: PlaytableCardOrigin;
  scope?: string | null;
  source?: string | null;
  authorityState?: StoryAuthorityState | null;
  promotion?: string | null;
}

export type PlaytableRelationType =
  | "same-source"
  | "same-scope"
  | "authority-contrast"
  | "madd-clown";

export interface PlaytableAdjacency {
  id: string;
  from: string;
  to: string;
  relationType: PlaytableRelationType;
  basis: string;
  birthday: string;
  status: "proposal";
  evidenceClass: "proposal";
  authority: "none";
  admission: "none";
}

export interface PlaytableHand {
  schema: "paula.playtable-hand/v1";
  id: string;
  seed: string;
  birthday: string;
  routeMode: "seeded-shuffle";
  cards: PlaytableCard[];
  adjacencies: PlaytableAdjacency[];
  authority: "none";
  admission: "none";
  notice: string;
}

export interface PlaytableActivation {
  schema: "paula.playtable-activation/v1";
  id: string;
  handId: string;
  cardId: string;
  activatedAt: string;
  reason: string;
  priorAuthorityState: StoryAuthorityState | null;
  authorityChange: "none";
  admission: "none";
  notice: string;
}

export interface PlaytableContext {
  hand: PlaytableHand;
  activations: PlaytableActivation[];
}

export interface PlaytableWorkspaceIdea {
  id: string;
  title: string;
  level?: string | null;
}

export interface PlaytableFocus {
  id?: string | null;
  title: string;
}

function clean(value: string, max = 600): string {
  return value.replace(/\s+/g, " ").trim().slice(0, max);
}

function hash32(value: string): number {
  let hash = 0x811c9dc5;
  for (const char of value) {
    hash ^= char.codePointAt(0) ?? 0;
    hash = Math.imul(hash, 0x01000193);
  }
  return hash >>> 0;
}

function rngFromSeed(seed: string): () => number {
  let state = hash32(seed) || 0x9e3779b9;
  return () => {
    state ^= state << 13;
    state ^= state >>> 17;
    state ^= state << 5;
    return (state >>> 0) / 0x100000000;
  };
}

function seededShuffle<T>(values: T[], seed: string): T[] {
  const result = [...values];
  const random = rngFromSeed(seed);
  for (let index = result.length - 1; index > 0; index -= 1) {
    const target = Math.floor(random() * (index + 1));
    [result[index], result[target]] = [result[target], result[index]];
  }
  return result;
}

export function buildPlaytableCards({
  focus,
  activeIdeas = [],
  authority,
}: {
  focus?: PlaytableFocus | null;
  activeIdeas?: PlaytableWorkspaceIdea[];
  authority?: StoryAuthoritySlice | null;
}): PlaytableCard[] {
  const cards: PlaytableCard[] = [];
  const seen = new Set<string>();

  if (focus?.title) {
    const id = focus.id ? "focus:" + focus.id : "focus:" + clean(focus.title, 120).toLowerCase();
    cards.push({
      id,
      label: "Current focus",
      text: clean(focus.title, 220),
      origin: "focus",
      scope: "workspace/focus",
    });
    seen.add(focus.id ?? focus.title);
  }

  for (const item of authority?.items ?? []) {
    cards.push({
      id: "authority:" + item.id,
      label: item.scope,
      text: clean(item.text),
      origin: "story-authority",
      scope: item.scope,
      source: item.source ?? null,
      authorityState: item.state,
      promotion: item.promotion ?? null,
    });
  }

  for (const idea of activeIdeas.slice(0, 12)) {
    if (seen.has(idea.id) || seen.has(idea.title)) continue;
    cards.push({
      id: "idea:" + idea.id,
      label: idea.level ? "Workspace " + idea.level : "Workspace idea",
      text: clean(idea.title, 220),
      origin: "workspace-idea",
      scope: idea.level ? "workspace/" + idea.level : "workspace/idea",
    });
  }

  return cards.slice(0, 20);
}

function classifyAdjacency(
  from: PlaytableCard,
  to: PlaytableCard,
): Pick<PlaytableAdjacency, "relationType" | "basis"> {
  if (from.source && to.source && from.source === to.source) {
    return {
      relationType: "same-source",
      basis: "both cards declare the same source carrier",
    };
  }

  if (from.scope && to.scope && from.scope === to.scope) {
    return {
      relationType: "same-scope",
      basis: "both cards declare the same local scope",
    };
  }

  if (
    from.authorityState &&
    to.authorityState &&
    from.authorityState !== to.authorityState
  ) {
    return {
      relationType: "authority-contrast",
      basis:
        "the cards currently carry different authority states; this does not rank or reconcile them",
    };
  }

  return {
    relationType: "madd-clown",
    basis:
      "the deal placed these cards beside one another; no stronger semantic relation has been earned",
  };
}

export function dealPlaytable(
  cards: PlaytableCard[],
  {
    seed,
    birthday,
    count = 4,
    pinId,
  }: {
    seed: string;
    birthday: string;
    count?: number;
    pinId?: string | null;
  },
): PlaytableHand {
  if (!seed.trim()) throw new Error("Playtable seed must be non-empty.");
  if (!birthday.trim() || Number.isNaN(Date.parse(birthday))) {
    throw new Error("Playtable birthday must be an explicit parseable date-time.");
  }
  if (cards.length < 2) throw new Error("Playtable needs at least two cards.");

  const unique = new Map(cards.map((card) => [card.id, card]));
  if (unique.size !== cards.length) throw new Error("Playtable card ids must be unique.");

  const safeCount = Math.max(2, Math.min(count, cards.length, 6));
  const pinned = pinId ? unique.get(pinId) ?? null : null;
  const rest = cards.filter((card) => card.id !== pinned?.id);
  const shuffled = seededShuffle(rest, seed);
  const selected = pinned
    ? [pinned, ...shuffled.slice(0, safeCount - 1)]
    : shuffled.slice(0, safeCount);

  const adjacencies: PlaytableAdjacency[] = selected.slice(0, -1).map((from, index) => {
    const to = selected[index + 1];
    const classification = classifyAdjacency(from, to);
    return {
      id: "playtable-edge-" + String(index + 1).padStart(3, "0"),
      from: from.id,
      to: to.id,
      ...classification,
      birthday,
      status: "proposal",
      evidenceClass: "proposal",
      authority: "none",
      admission: "none",
    };
  });

  return {
    schema: "paula.playtable-hand/v1",
    id: "playtable-" + hash32(seed + "|" + birthday).toString(16).padStart(8, "0"),
    seed,
    birthday,
    routeMode: "seeded-shuffle",
    cards: selected,
    adjacencies,
    authority: "none",
    admission: "none",
    notice:
      "This is a temporary creative arrangement. Adjacency is not sequence, ancestry, causation, canon, or acceptance.",
  };
}

export function createPlaytableActivation(
  hand: PlaytableHand,
  cardId: string,
  activatedAt: string,
  reason = "Paula marked this card as newly relevant from this Playtable hand.",
): PlaytableActivation {
  const card = hand.cards.find((candidate) => candidate.id === cardId);
  if (!card) throw new Error("Activation card must belong to the Playtable hand.");
  if (!activatedAt.trim() || Number.isNaN(Date.parse(activatedAt))) {
    throw new Error("Activation time must be an explicit parseable date-time.");
  }

  return {
    schema: "paula.playtable-activation/v1",
    id:
      "activation-" +
      hash32(hand.id + "|" + cardId + "|" + activatedAt).toString(16).padStart(8, "0"),
    handId: hand.id,
    cardId,
    activatedAt,
    reason: clean(reason, 500),
    priorAuthorityState: card.authorityState ?? null,
    authorityChange: "none",
    admission: "none",
    notice:
      "This records that the card became relevant again now. It does not rewrite its earlier state or promote it.",
  };
}

export function buildPlaytableBlock(context?: PlaytableContext | null): string {
  if (!context) return "";

  const cardLines = context.hand.cards.map((card, index) => {
    const authority = card.authorityState
      ? " [" + card.authorityState.toUpperCase() + "]"
      : "";
    return (
      String(index + 1) +
      ". " +
      card.label +
      authority +
      " — " +
      clean(card.text, 500)
    );
  });

  const edgeLines = context.hand.adjacencies.map(
    (edge) =>
      "- " +
      edge.from +
      " -> " +
      edge.to +
      " [" +
      edge.relationType.toUpperCase() +
      "] " +
      edge.basis,
  );

  const activationLines = context.activations.map((activation) => {
    const card = context.hand.cards.find((candidate) => candidate.id === activation.cardId);
    return (
      "- " +
      (card?.text ?? activation.cardId) +
      " woke up at " +
      activation.activatedAt +
      "; authority change=none"
    );
  });

  return [
    "PLAYTABLE — TEMPORARY ARRANGEMENT",
    "hand: " + context.hand.id,
    "birthday: " + context.hand.birthday,
    "seed: " + context.hand.seed,
    "notice: " + context.hand.notice,
    "",
    "CARDS",
    ...cardLines,
    "",
    "ADJACENCY RECEIPTS",
    ...edgeLines,
    ...(activationLines.length ? ["", "ACTIVATIONS", ...activationLines] : []),
    "",
    "PLAYTABLE LAW",
    "- ARRANGEMENT != SEQUENCE",
    "- ADJACENCY != ANCESTRY",
    "- SELECTION != CAUSE",
    "- RECURRENCE != CANON",
    "- ACTIVATED NOW != SECRETLY IMPORTANT THEN",
    "- AI may explore the hand. Paula still decides what to keep, mutate, hold, or discard.",
  ].join("\n");
}

export function parsePlaytableContext(raw: string): PlaytableContext | null {
  try {
    const value = JSON.parse(raw) as PlaytableContext;
    if (
      value?.hand?.schema !== "paula.playtable-hand/v1" ||
      !Array.isArray(value.hand.cards) ||
      value.hand.cards.length < 2 ||
      !Array.isArray(value.hand.adjacencies) ||
      !Array.isArray(value.activations)
    ) {
      return null;
    }
    return value;
  } catch {
    return null;
  }
}
