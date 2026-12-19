import type { Scenario } from "@/driveiq/data/scenarios";
import type { Bridge } from "../events";
import { hatchback } from "../actors";
import { glow, mirror, rear } from "../fleet";
import { mirrorApproach, mirrorCheckpoint, mirrorOutcome } from "../passing";
import { avenue, motorcycle } from "../urban";
import { svg } from "../street";
import QuizScene from "./QuizScene";

type Pose = ReturnType<typeof mirrorApproach>;

export default class BlindSpotScene extends QuizScene<Pose> {
  constructor(bridge: Bridge, blindSpot: Scenario) {
    super(bridge, blindSpot, mirrorCheckpoint, mirrorApproach, mirrorOutcome);
  }

  protected artwork() {
    return {
      avenue, motorcycle, rear, mirror, leftMirror: mirror.replace("RIGHT", "LEFT"),
      marker: svg(88, 10, '<rect width="88" height="10" rx="4" fill="#fff8e9"/>'),
      distant: hatchback.replace("#ffad62", "#e2fcf6").replace("#f95829", "#4eb1b5")
        .replace("#c33425", "#2b7888").replace("#902435", "#1a4e6b"),
      amberGlow: glow("#ffab00"), red: glow("#ff2324"),
    };
  }

  protected build() {
    const sky = this.add.image(0, 0, "sky").setOrigin(0);
    const blocks = [0, 1].map(() => this.add.image(0, 0, "avenue").setOrigin(0));
    const lines = Array.from({ length: 10 }, () => this.add.image(0, 0, "marker").setAngle(-8));
    const distant = this.vehicle("distant");
    const learner = this.vehicle();
    const rider = this.vehicle("motorcycle", [39, 187], 180, 220);
    distant.car.setScale(.54).setAngle(-8);
    learner.car.setScale(.83).setAngle(-8);
    rider.car.setScale(.71).setAngle(-8);
    learner.car.addAt(this.add.image(-27, -3, "rear").setOrigin(0), 1);
    const lamp = this.add.circle(18, 75, 10, 0xffe766);
    const beam = this.add.image(18, 75, "amberGlow").setScale(1.45);
    const turn = this.add.image(304, 85, "amberGlow");
    learner.car.add([beam, lamp, turn]);

    const alert = this.add.image(0, 0, "red").setScale(2);
    const ring = this.add.circle(0, 0, 62).setStrokeStyle(7, 0xff4536);
    const left = this.add.image(837, 104, "leftMirror").setScale(.84);
    const right = this.add.image(1119, 104, "mirror");
    const slope = Math.tan(8 * Math.PI / 180);

    return (p: Pose) => {
      sky.x = this.reduced ? 0 : -p.road * .07;
      blocks.forEach((block, i) => {
        const x = i * 1280 - (this.reduced ? 0 : Math.round(p.road) % 1280);
        block.setPosition(x, -200 - x * slope);
      });
      lines.forEach((line, i) => {
        const x = i * 160 - p.road % 160;
        line.setPosition(x, 590 - x * slope);
      });
      const ahead = 952 + .08 * p.road;
      distant.move(ahead, 445 - ahead * slope, (p.road + ahead) / .54);
      learner.move(p.learner, 421 - p.learner * slope + 192 * p.lane,
        (p.road + p.learner) / .83, p.braking);
      rider.move(p.bike, 601 - p.bike * slope, (p.road + p.bike) / .71);
      const lit = p.signal && Math.cos(p.blink * Math.PI * 3) > -.12;
      [beam, lamp, turn].forEach(light => light.setVisible(lit));
      left.setAlpha(p.left);
      right.setAlpha(p.mirror).setScale(this.reduced ? .9 : .9 + .13 * p.check);
      const pulse = p.danger * this.warningAlpha;
      const x = p.learner + 26;
      alert.setPosition(x, 597 - x * slope).setAlpha(pulse);
      ring.setPosition(x, 597 - x * slope).setAlpha(pulse);
    };
  }
}
