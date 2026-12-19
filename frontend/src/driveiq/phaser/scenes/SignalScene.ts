import type { Scenario } from "@/driveiq/data/scenarios";
import type { Bridge } from "../events";
import { front, junction, signal } from "../traffic";
import { glow, rear } from "../fleet";
import { signalApproach, signalCheckpoint, signalOutcome } from "../driving";
import QuizScene from "./QuizScene";

type Pose = ReturnType<typeof signalApproach>;

export default class SignalScene extends QuizScene<Pose> {
  constructor(bridge: Bridge, amber: Scenario) {
    super(bridge, amber, signalCheckpoint, signalApproach, signalOutcome);
  }

  protected artwork() {
    return { junction, signal, rear, taxi: front("#ffbc41"), blue: front("#47a9b8"),
      amberGlow: glow("#ffaf00"), redGlow: glow("#ff2c21") };
  }

  private pole(x: number, y: number, scale: number) {
    this.add.image(x, y, "signal").setOrigin(.5, 1).setScale(scale);
    const lights = [0xff4233, 0xffb719, 0x35ef98].map((color, i) =>
      this.add.circle(x, y - (225 - i * 54) * scale, 20 * scale, color));
    return (active: number) => lights.forEach((light, i) => light.setVisible(i === active));
  }

  protected build() {
    this.add.image(0, 0, "sky").setOrigin(0);
    this.add.image(0, 0, "junction").setOrigin(0);
    const main = this.pole(648, 286, .94);
    const other = this.pole(923, 243, .59);
    const glow = this.add.image(648, 125, "amberGlow");
    const taxi = this.add.image(0, 0, "taxi").setOrigin(.5, 1);
    const blue = this.add.image(0, 0, "blue").setOrigin(.5, 1);
    const learner = this.vehicle();
    learner.car.setAngle(-8);
    learner.car.addAt(this.add.image(-27, -3, "rear").setOrigin(0), 1);
    const flash = this.add.image(813, 341, "redGlow").setScale(2.6);
    const ring = this.add.circle(813, 341, 75).setStrokeStyle(7, 0xff4c37);

    return (p: Pose) => {
      main(p.light);
      other(p.cross > 0 ? 2 : 0);
      const intensity = this.reduced ? 0 : p.pulse;
      glow.setAlpha(p.light === 1 ? .34 + .6 * intensity : 0).setScale(1 + intensity * .45);
      const scale = .78 - .00016 * p.nose;
      const x = p.nose - 332 * scale;
      learner.car.setScale(scale);
      learner.move(x, 498 - .14 * x - 140 * scale + p.lane, p.nose / scale, p.braking);
      const place = (image: Phaser.GameObjects.Image, offset: number) => {
        image.setPosition(841 + .218 * offset, 232 + offset).setScale(.49 + .0016 * offset);
      };
      place(taxi, p.cross);
      place(blue, -66 + .74 * p.cross);
      const pulse = p.danger * this.warningAlpha;
      flash.setAlpha(pulse);
      ring.setAlpha(pulse);
    };
  }
}
