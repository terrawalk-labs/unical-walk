import { resolve } from "node:path";
import { defineConfig } from "vite";

export default defineConfig({
  base: "/unical-walk/",
  // API writes the survey snapshots after each capture. Reloading here
  // would interrupt the queue before the next direction.
  server: {watch: {ignored: ["**/public/survey/*.json"]}},
  build: {
    chunkSizeWarningLimit: 600,
    rollupOptions: {
      input: {
        main: resolve(__dirname, "index.html"),
        survey: resolve(__dirname, "survey.html"),
      },
      output: {
        manualChunks(id) {
          if (id.includes("node_modules/three/examples/")) return "three-extras";
          if (id.includes("node_modules/three-mesh-bvh")) return "three-bvh";
          if (id.includes("node_modules/three/")) return "three-core";
        },
      },
    },
  },
});
