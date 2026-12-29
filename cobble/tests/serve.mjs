// Serves dist/ for the browser tests, as it was built: node tests/serve.mjs <port>
process.argv.push("--quiet");
process.env.SERVE_ONLY = "1";
const { serve } = await import("../build.mjs");
serve(undefined, Number(process.argv[2]));
