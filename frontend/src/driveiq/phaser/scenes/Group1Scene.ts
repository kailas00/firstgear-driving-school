import { frames } from "../actors";
import { beam, night, pedestrian } from "../people";
import { street, svg } from "../street";
import { approach, outcome, smooth } from "../timeline";
import MainScene, { type Frame } from "./MainScene";

export default class Group1Scene extends MainScene {
  protected artwork() {
    const assets = super.artwork();
    Object.assign(assets, { street, night, beam,
      ball: svg(38,38,'<circle cx="19" cy="19" r="18" fill="#ffce4d"/><path d="M2 18q20-17 34 0M2 18q20 17 34 0" stroke="#db5033" stroke-width="5" fill="none"/>') });
    for (let i = 0; i < frames; i++) assets["walk" + i] = pedestrian(this.scenario.id, i);
    return assets;
  }

  protected build() {
    const { id } = this.scenario;
    const sky = this.add.image(0, 0, "sky").setOrigin(0);
    this.add.image(0, 0, "street").setOrigin(0);
    if (id === 4) this.add.image(0, 0, "night").setOrigin(0);
    const learner = this.vehicle();
    const light = this.add.image(300, 31, "beam").setOrigin(0).setVisible(id === 4);
    learner.car.add([light]);
    const feet = this.add.image(0, 0, "shadow").setDisplaySize(106, 20);
    const walker = this.add.image(0, 0, "walk0").setOrigin(.5, 165 / 170);
    const ball = this.add.image(0, 0, "ball").setVisible(id === 3);
    const warn = this.warning();
    return (p: Frame) => {
      const a = p.approach;
      const motion = a < 1 ? approach(a * 7) : outcome(p.safe * 5, true, 2);
      const nose = id === 4 ? 20 + a * 380 + 550 * p.safe + 197 * p.risk
        : motion.nose + (id === 3 ? 130 : 212) * p.risk;
      sky.x = this.reduced ? -30 : -30 - nose * .055;
      learner.move(nose - 320, 347, nose, p.risk ? p.risk > .8 : motion.braking && id !== 4);
      const progress = id === 3 ? .26 * smooth((a - .49) / .51) + .74 * smooth(p.safe / .59)
        : id === 2 ? .41 * a + .59 * smooth(p.safe / .62) : motion.progress;
      const x = 520 + progress * 240;
      const y = 348 + progress * 320;
      const frame = Math.floor((progress * (id === 2 ? 6 : 4.5) + .25) * frames) % frames;
      walker.setVisible(id !== 4).setPosition(x, y).setScale((.88 + .24 * progress) * (id === 3 ? .72 : 1))
        .setTexture("walk" + frame);
      feet.setVisible(id !== 4).setPosition(x, y);
      const roll = .51 * smooth((a - .39) / .61) + .49 * smooth(p.safe / .49);
      ball.setPosition(534 + 260 * roll, 352 + 320 * roll).setRotation(roll * 21);
      warn(id === 4 ? 625 : x - 41, id === 4 ? 448 : y - 37, p);
    };
  }
}
