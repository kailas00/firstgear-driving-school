export type QuizEvents = {
  scenarioRestarted: { id: number };
  scenarioStarted: { id: number };
  checkpointReached: { id: number };
  answerSubmitted: { id: number; answer: number };
  outcomeStarted: { id: number };
  outcomeFinished: { id: number; correct: boolean };
  scenarioCompleted: { id: number };
};

export function createBridge() {
  const target = new EventTarget();
  return {
    on<K extends keyof QuizEvents>(name: K, callback: (data: QuizEvents[K]) => void) {
      const listener = (event: Event) => callback((event as CustomEvent<QuizEvents[K]>).detail);
      target.addEventListener(name, listener);
      return () => target.removeEventListener(name, listener);
    },
    emit<K extends keyof QuizEvents>(name: K, detail: QuizEvents[K]) {
      target.dispatchEvent(new CustomEvent(name, { detail }));
    },
  };
}

export type Bridge = ReturnType<typeof createBridge>;
