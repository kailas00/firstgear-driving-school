import { scenarios, type Scenario } from "@/driveiq/data/scenarios";

export const resultKey = "driveiq_last_result";
export const batchKey = "driveiq_batch_index";
export const disclaimer = "DriveIQ is an educational road safety tool. It does not replace professional driving instruction or official licensing examinations.";

/**
 * Split the 50 scenarios into 3 balanced batches (17, 17, 16) by dealing each
 * group round-robin across batches, then interleaving groups so similar
 * scenarios never appear back-to-back.
 */
function buildBatches(all: Scenario[]): [Scenario[], Scenario[], Scenario[]] {
  const byGroup = new Map<number, Scenario[]>();
  for (const s of all) {
    const list = byGroup.get(s.group) ?? [];
    list.push(s);
    byGroup.set(s.group, list);
  }

  const groupOrder = [1, 6, 3, 8, 2, 7, 4, 9, 5, 10];
  const buckets: [Scenario[], Scenario[], Scenario[]] = [[], [], []];
  let deal = 0;

  for (const g of groupOrder) {
    const items = byGroup.get(g) ?? [];
    for (const item of items) {
      buckets[deal % 3].push(item);
      deal += 1;
    }
  }

  // Spread within each batch by interleaving across groups (round-robin by group).
  const spread = (items: Scenario[], offset: number): Scenario[] => {
    const grouped = new Map<number, Scenario[]>();
    for (const item of items) {
      const arr = grouped.get(item.group) ?? [];
      arr.push(item);
      grouped.set(item.group, arr);
    }
    const rotatedGroups = [
      ...groupOrder.slice(offset),
      ...groupOrder.slice(0, offset),
    ];
    const out: Scenario[] = [];
    let remaining = items.length;
    while (remaining > 0) {
      for (const g of rotatedGroups) {
        const arr = grouped.get(g);
        if (arr && arr.length > 0) {
          out.push(arr.shift()!);
          remaining -= 1;
        }
      }
    }
    return out;
  };

  return [
    spread(buckets[0], 0),
    spread(buckets[1], 3),
    spread(buckets[2], 6),
  ];
}

export const batches = buildBatches(scenarios);

export function getBatch(batchIndex: number): Scenario[] {
  return batches[((batchIndex % 3) + 3) % 3];
}

export function readBatchIndex(): number {
  try {
    const raw = Number(localStorage.getItem(batchKey) ?? "0");
    if (Number.isInteger(raw) && raw >= 0 && raw < 3) return raw;
  } catch {
    // Storage can be disabled.
  }
  return 0;
}

export function advanceBatchIndex(current: number): number {
  const next = (current + 1) % 3;
  try {
    localStorage.setItem(batchKey, String(next));
  } catch {
    // Storage can be disabled.
  }
  return next;
}

export type Result = { score: number; correct: number; incorrect: number; accuracy: number };
type Phase = "landing" | "playing" | "question" | "outcome" | "results";
export type Quiz = {
  batchIndex: number;
  currentQuestion: number;
  phase: Phase;
  selectedAnswer: number | null;
  answers: number[];
  finished: boolean;
};

export const initial: Quiz = {
  batchIndex: 0,
  currentQuestion: 1,
  phase: "landing",
  selectedAnswer: null,
  answers: [],
  finished: false,
};

type Action =
  | { type: "start"; batchIndex?: number }
  | { type: "reset"; batchIndex?: number }
  | { type: "restart" | "checkpoint" | "finish" | "next"; id: number }
  | { type: "select" | "submit"; id: number; answer: number };

export function transition(state: Quiz, action: Action): Quiz {
  if (action.type === "reset") {
    return { ...initial, batchIndex: action.batchIndex ?? state.batchIndex };
  }
  if (action.type === "start") {
    return {
      ...initial,
      batchIndex: action.batchIndex ?? state.batchIndex,
      phase: "playing",
    };
  }
  const activeBatch = getBatch(state.batchIndex);
  const currentScenario = activeBatch[state.currentQuestion - 1];
  if (!currentScenario || action.id !== currentScenario.id) return state;

  switch (action.type) {
    case "restart":
      if (state.phase !== "question" && state.phase !== "playing") return state;
      return { ...state, selectedAnswer: null, phase: "playing" };
    case "checkpoint":
      return state.phase === "playing" ? { ...state, phase: "question" } : state;
    case "select":
      if (state.phase !== "question" || !currentScenario.options[action.answer]) return state;
      return { ...state, selectedAnswer: action.answer };
    case "submit":
      if (state.phase !== "question" || state.selectedAnswer !== action.answer) return state;
      return { ...state, phase: "outcome", answers: [...state.answers, action.answer] };
    case "finish":
      if (state.phase !== "outcome" || state.finished) return state;
      return {
        ...state,
        finished: true,
        phase: state.currentQuestion === activeBatch.length ? "results" : "outcome",
      };
    case "next":
      if (state.phase !== "outcome" || !state.finished) return state;
      return {
        ...initial,
        batchIndex: state.batchIndex,
        phase: "playing",
        currentQuestion: state.currentQuestion + 1,
        answers: state.answers,
      };
  }
}

export function summarize(answers: number[], batch: Scenario[]): Result {
  const correct = answers.filter(
    (answer, index) => batch[index] && answer === batch[index].correctIndex
  ).length;
  const total = batch.length || 1;
  return {
    correct,
    incorrect: answers.length - correct,
    score: correct * 100,
    accuracy: answers.length ? Math.round((correct * 100) / total) : 0,
  };
}

export function performanceMessage(accuracy: number) {
  if (accuracy >= 90) return "Excellent road safety awareness!";
  if (accuracy >= 70) return "Great work! A little more practice will make you even better.";
  if (accuracy >= 50) return "Good start. Keep practising important road safety decisions.";
  return "Every mistake is an opportunity to learn. Give it another try!";
}

export function readResult(): Result | null {
  try {
    const saved = JSON.parse(localStorage.getItem(resultKey) ?? "null");
    if (
      saved &&
      Number.isInteger(saved.correct) &&
      saved.correct >= 0 &&
      Number.isInteger(saved.incorrect) &&
      saved.incorrect >= 0 &&
      Number.isInteger(saved.score) &&
      Number.isInteger(saved.accuracy)
    ) {
      return saved;
    }
  } catch {
    // Storage can be disabled or contain invalid data.
  }
  return null;
}
