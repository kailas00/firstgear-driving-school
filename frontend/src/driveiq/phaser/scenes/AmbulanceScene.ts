import type { Scenario } from "@/driveiq/data/scenarios";
import type { Bridge } from "../events";
import { boulevard, front } from "../traffic";
import { coach, glow, mirror, rescue, scooter } from "../fleet";
import { rescueApproach, rescueCheckpoint, rescueOutcome } from "../driving";
import QuizScene from "./QuizScene";

type Pose = ReturnType<typeof rescueApproach>;

export default class AmbulanceScene extends QuizScene<Pose> {
  constructor(bridge: Bridge, ambulance: Scenario) {
    super(bridge, ambulance, rescueCheckpoint, rescueApproach, rescueOutcome);
  }

  protected artwork() {
    return { boulevard, coach, rescue, scooter, mirror, reflection: front("#fff8e2", true),
      blueGlow: glow("#2288ff"), redGlow: glow("#ff302e") };
  }

  protected build() {
    const sky = this.add.image(0, 0, "sky").setOrigin(0);
    const tiles = [0, 1].map(() => this.add.image(0, 0, "boulevard").setOrigin(0));
    const bus = this.vehicle("coach", [82, 409], 220, 490);
    const learner = this.vehicle();
    const bike = this.vehicle("scooter", [39, 152], 180, 190);
    const van = this.vehicle("rescue", [78, 356], 204, 430);
    bus.car.setScale(.65);
    learner.car.setScale(.7);
    bike.car.setScale(.56);
    van.car.setScale(.6);

    const red = this.add.image(255, 15, "redGlow");
    const blue = this.add.image(292, 15, "blueGlow");
    van.car.add([red, blue]);
    const edge = this.add.image(0, 380, "redGlow").setDisplaySize(210, 1000);
    const alert = this.add.image(0, 0, "redGlow").setScale(2);
    const ring = this.add.circle(0, 0, 59).setStrokeStyle(6, 0xff472c);
    const inset = this.add.container(188, 119);
    const reflection = this.add.image(0, 65, "reflection").setOrigin(.5, 1);
    const beacon = this.add.image(0, -17, "blueGlow").setScale(.7);
    inset.add([this.add.image(0, 0, "mirror"), reflection, beacon]);

    return (p: Pose) => {
      sky.x = this.reduced ? 0 : -p.road * .055;
      tiles.forEach((tile, i) => tile.x = i * 1280 - (this.reduced ? 0 : p.road % 1280));
      bus.move(p.bus, 224, (p.bus + p.road) / .65);
      learner.move(p.learner, 269 + p.shift, (p.learner + p.road) / .7, p.braking);
      bike.move(p.bike, 253 + p.bikeLane, (p.bike + p.road) / .56, p.bikeBrake);
      van.move(p.van, 369 + p.vanShift, (p.van + p.road) / .6, p.vanBrake);

      const wave = this.reduced ? .5 : .5 + .5 * Math.sin(this.elapsed * 12);
      red.setAlpha(wave);
      blue.setAlpha(1 - wave);
      edge.setTexture(wave > .5 ? "redGlow" : "blueGlow").setAlpha(p.flash * (.13 + wave * .15));
      inset.setAlpha(p.mirror).setScale(this.reduced ? 1 : 1 + .27 * p.glance);
      const size = .4 + .27 * Math.min(1, Math.max(0, (p.van + 220) / 375));
      reflection.setScale(size);
      beacon.setTexture(wave > .5 ? "redGlow" : "blueGlow").setY(65 - 126 * size);
      const strength = p.danger * (.5 + .5 * wave);
      const y = p.bikeBrake ? 323 : 416;
      alert.setPosition(p.focus, y).setAlpha(strength);
      ring.setPosition(p.focus, y).setAlpha(strength);
    };
  }
}
