import { scenarios } from "@/driveiq/data/scenarios";

export const resultKey = "driveiq_last_result";
export const maximum = scenarios.length * 100;
export const disclaimer = "DriveIQ is an educational road safety tool. It does not replace professional driving instruction or official licensing examinations.";

export type Result = { score: number; correct: number; incorrect: number; accuracy: number };
type Phase = "landing" | "playing" | "question" | "outcome" | "results";
export type Quiz = {
  currentQuestion: number;
  phase: Phase;
  selectedAnswer: number | null;
  answers: number[];
  finished: boolean;
};

export const initial: Quiz = {
  currentQuestion: 1, phase: "landing", selectedAnswer: null, answers: [], finished: false,
};

type Action =
  | { type: "start" | "reset" }
  | { type: "restart" | "checkpoint" | "finish" | "next"; id: number }
  | { type: "select" | "submit"; id: number; answer: number };

export function transition(state: Quiz, action: Action): Quiz {
  if (action.type === "reset") return initial;
  if (action.type === "start") return { ...initial, phase: "question" };
  if (!("id" in action) || action.id !== state.currentQuestion) return state;
  switch (action.type) {
    case "restart":
      if (state.phase !== "question" && state.phase !== "playing") return state;
      return { ...state, selectedAnswer: null, phase: "question" };
    case "checkpoint":
      return state.phase === "playing" ? { ...state, phase: "question" } : state;
    case "select":
      if (state.phase !== "question" || !scenarios[action.id - 1].options[action.answer]) return state;
      return { ...state, selectedAnswer: action.answer };
    case "submit":
      if (state.phase !== "question" || state.selectedAnswer !== action.answer) return state;
      return { ...state, phase: "outcome", finished: true, answers: [...state.answers, action.answer] };
    case "finish":
      if (state.phase !== "outcome" || state.finished) return state;
      return { ...state, finished: true, phase: action.id === scenarios.length ? "results" : "outcome" };
    case "next":
      if (state.phase !== "outcome" || !state.finished) return state;
      if (action.id >= scenarios.length) {
        return { ...state, phase: "results" };
      }
      return { ...initial, phase: "question", currentQuestion: action.id + 1, answers: state.answers };
  }
}

export function summarize(answers: number[]): Result {
  const correct = answers.filter((answer, index) => answer === scenarios[index].correctIndex).length;
  return {
    correct, incorrect: answers.length - correct, score: correct * 100,
    accuracy: answers.length ? Math.round(correct * 100 / answers.length) : 0,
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
    if (saved && Number.isInteger(saved.correct) && saved.correct >= 0 &&
      saved.correct <= scenarios.length && saved.incorrect === scenarios.length - saved.correct &&
      saved.score === saved.correct * 100 && saved.accuracy === Math.round(saved.score / scenarios.length)) {
      return saved;
    }
  } catch {
    // Storage can be disabled or contain invalid data.
  }
  return null;
}
