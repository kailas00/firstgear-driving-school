import type { Scenario } from "@/driveiq/data/scenarios";
import type { Bridge } from "../events";
import { hatchback } from "../actors";
import { country, hillside, lorry } from "../country";
import { glow } from "../fleet";
import { gradient, svg } from "../street";
import { smooth } from "../timeline";
import { bend, bendApproach, bendCheckpoint, bendDuration, bendOutcome } from "../passing";
import QuizScene from "./QuizScene";

type Pose = ReturnType<typeof bendApproach>;

export default class OvertakingScene extends QuizScene<Pose> {
  constructor(bridge: Bridge, overtaking: Scenario) {
    super(bridge, overtaking, bendCheckpoint, bendApproach, bendOutcome, bendDuration);
  }

  protected artwork() {
    const valley = svg(1540, 360, `${gradient("air","#8cd5e9","#fff0c4")}
      <path d="M0 0h1540v360H0z" fill="url(#air)"/>
      <circle cx="899" cy="89" r="54" fill="#fff5c7"/>
      <path d="M0 158Q130 5 341 139T710 126T1070 144T1540 91V360H0" fill="#9dbf9b"/>
      <path d="M0 217Q245 60 426 172T869 174T1301 143L1540 201V360H0" fill="#77ac8a"/>`);
    return {
      valley, first: country(0), second: country(1), hillside, lorry,
      opposing: hatchback.replace("#ffad62", "#9ee1ef").replace("#f95829", "#358fbb")
        .replace("#c33425", "#286a9b").replace("#902435", "#254268"),
      red: glow("#ff2424"), amber: glow("#ffbf22"),
    };
  }

  protected build() {
    const valley = this.add.image(0, 0, "valley").setOrigin(0);
    const first = this.add.image(0, 0, "first").setOrigin(0);
    const second = this.add.image(0, 0, "second").setOrigin(0);
    const truck = this.vehicle("lorry", [74, 144, 374], 232, 450);
    const learner = this.vehicle();
    const other = this.vehicle("opposing");
    truck.car.setScale(.6);
    learner.car.setScale(.6);
    other.car.setScale(-.6, .6);
    const indicator = this.add.image(305, 86, "amber");
    learner.car.add([indicator]);
    const trees = this.add.image(0, 0, "hillside").setOrigin(0);
    const flash = this.add.image(708, 509, "red").setScale(2.5);
    const ring = this.add.circle(708, 509, 75).setStrokeStyle(7, 0xff473a);

    return (p: Pose) => {
      valley.x = this.reduced ? 0 : -p.camera * .05;
      first.x = -Math.round(p.camera);
      second.x = first.x + 2750;
      trees.x = 2200 - p.camera;
      trees.setAlpha(1 - smooth((p.camera - 1240) / 174));

      // Anchor both axles to the road profile and rotate about the rear contact.
      const place = (vehicle: typeof truck, x: number, lane: number,
        width: number, height: number, braking = false) => {
        const world = x + p.camera;
        const slope = (bend(world + width) - bend(world)) / width;
        const angle = Math.atan(slope);
        vehicle.car.setRotation(angle);
        vehicle.move(x + height * Math.sin(angle),
          435 + lane * 121 + bend(world) - height * Math.cos(angle),
          world / (width < 0 ? -.6 : .6), braking);
      };
      place(truck, p.truck, 0, 270, 139);
      place(learner, p.learner, p.lane, 192, 84, p.braking);
      place(other, p.oncoming + 192, 1, -192, 84);
      indicator.setAlpha(p.signal ? .6 + .4 * Math.cos(this.elapsed * 14) : 0);
      const y = 511 + bend(p.camera + 708);
      const strength = p.danger * this.warningAlpha;
      flash.setY(y).setAlpha(strength);
      ring.setY(y).setAlpha(strength);
    };
  }
}
