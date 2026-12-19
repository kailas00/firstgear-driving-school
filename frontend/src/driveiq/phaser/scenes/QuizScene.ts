import Phaser from "phaser";
import type { Scenario } from "@/driveiq/data/scenarios";
import type { Bridge } from "../events";
import { brake, hatchback, shadow, wheel } from "../actors";
import { skyline } from "../street";
import { reducedMotion, safeDuration, unsafeDuration } from "../timeline";

type Feedback = { danger: number; replay: boolean };

export default abstract class QuizScene<P extends Feedback> extends Phaser.Scene {
  protected elapsed = 0;

  protected get reduced() { return reducedMotion(); }
  protected get warningAlpha() { return this.reduced ? .8 : .74 + .26 * Math.sin(this.elapsed * 14); }

  private stage: "approach" | "paused" | "outcome" | "done" = "approach";
  private answer = -1;
  private draw!: (pose: P) => void;
  private banner!: Phaser.GameObjects.Text;

  constructor(
    private readonly bridge: Bridge,
    protected readonly scenario: Scenario,
    private readonly checkpoint: number,
    private readonly approach: (time: number) => P,
    private readonly outcome: (time: number, correct: boolean, option: number) => P,
    private readonly correctDuration = safeDuration,
  ) {
    super(scenario.title);
  }

  protected abstract artwork(): Record<string, string>;
  protected abstract build(): (pose: P) => void;

  preload() {
    const urls: string[] = [];
    const assets = { sky: skyline, brake, hatchback, shadow, wheel, ...this.artwork() };
    for (const [key, source] of Object.entries(assets)) {
      const url = URL.createObjectURL(new Blob([source], { type: "image/svg+xml" }));
      urls.push(url);
      this.load.svg(key, url);
    }
    const release = () => urls.splice(0).forEach(url => URL.revokeObjectURL(url));
    this.load.once("complete", release);
    this.events.once("destroy", release);
  }

  protected vehicle(body = "hatchback", axles = [64, 251], height = 140, width = 320) {
    const car = this.add.container(0, 0);
    const wheels = axles.map(x => this.add.image(x, height - 29, "wheel"));
    const light = this.add.image(17, height - 65, "brake");
    car.add([
      this.add.image(width / 2, height - 1, "shadow").setDisplaySize(width + 40, 42),
      this.add.image(0, 0, body).setOrigin(0),
      ...wheels, light,
    ]);
    const move = (x: number, y: number, distance: number, braking = false) => {
      car.setPosition(x, y);
      wheels.forEach(w => w.setRotation(distance / 29));
      light.setVisible(braking);
    };
    return { car, move };
  }

  create() {
    this.draw = this.build();
    this.banner = this.add.text(640, 28, "", {
      fontFamily: "Arial", fontSize: "32px", fontStyle: "bold",
      color: "#ffffff", padding: { x: 22, y: 11 },
    }).setOrigin(.5, 0).setDepth(100);
    const { id } = this.scenario;
    const unsubscribe = this.bridge.on("answerSubmitted", event => {
      if (this.stage !== "paused" || event.id !== id) return;
      this.stage = "outcome";
      this.elapsed = 0;
      this.answer = event.answer;
      this.bridge.emit("outcomeStarted", { id });
    });
    const replay = this.bridge.on("scenarioRestarted", event => {
      if (event.id !== id || this.stage !== "paused") return;
      this.elapsed = 0;
      this.stage = "approach";
      this.renderFrame(this.approach(0));
    });
    this.events.once("shutdown", replay);
    this.events.once("destroy", replay);
    this.events.once("shutdown", unsubscribe);
    this.events.once("destroy", unsubscribe);
    this.renderFrame(this.approach(0));
    this.bridge.emit("scenarioStarted", { id });
  }

  private renderFrame(pose: P) {
    this.draw(pose);
    this.banner.setVisible(pose.danger > .01 || pose.replay);
    if (this.banner.visible) {
      this.banner.setText(pose.replay ? "Safe replay" : "Unsafe")
        .setBackgroundColor(pose.replay ? "#10685b" : "#bb2028");
    }
  }

  update(_time: number, delta: number) {
    if (this.stage === "paused" || this.stage === "done") return;
    this.elapsed += Math.min(delta, 80) / 1000;
    const id = this.scenario.id;
    if (this.stage === "approach") {
      this.renderFrame(this.approach(Math.min(this.elapsed, this.checkpoint)));
      if (this.elapsed >= this.checkpoint) {
        this.stage = "paused";
        this.bridge.emit("checkpointReached", { id });
      }
      return;
    }
    const correct = this.answer === this.scenario.correctIndex;
    this.renderFrame(this.outcome(this.elapsed, correct, this.answer));
    if (this.elapsed >= (correct ? this.correctDuration : unsafeDuration)) {
      this.stage = "done";
      this.bridge.emit("outcomeFinished", { id, correct });
    }
  }
}
