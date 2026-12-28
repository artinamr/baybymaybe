import os from "node:os";
const read = () => os.cpus().reduce(([i, t], c) => [i + c.times.idle, t + Object.values(c.times).reduce((a, b) => a + b, 0)], [0, 0]);
const a = read();
await new Promise((r) => setTimeout(r, 1500));
const b = read();
console.log(`busy ${(100 * (1 - (b[0] - a[0]) / (b[1] - a[1]))).toFixed(0)}%, free memory ${(os.freemem() / 1e9).toFixed(1)} GB`);
