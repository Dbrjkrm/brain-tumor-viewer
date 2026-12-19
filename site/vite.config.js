// =============================================================================
// site/vite.config.js: settings for Vite, the tool that runs the site on the
// laptop ("npm run dev") and later packs it into plain files for the web
// ("npm run build").
//
// Why this file exists: during development the viewer needs real scans, but
// scans must never be inside the project folder (docs/PROJECT_RULES.md, "Data
// rules"). So the small plugin below lets the development server, and only the
// development server, hand out files from C:\BrainTumorData\web_dev when the
// page asks for an address starting with /local-data/. A built site has no
// such address, so no scan can end up in a build.
// =============================================================================

import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

// This folder (site/) and the repo's results/ folder, as full paths.
const SITE_FOLDER = fileURLToPath(new URL(".", import.meta.url));
const RESULTS_FOLDER = path.resolve(SITE_FOLDER, "..", "results");

// The folder on this laptop that holds the web-ready files for development.
const LOCAL_DATA_FOLDER = "C:/BrainTumorData/web_dev";

// A plugin is a bundle of extra behaviour for Vite. "apply: 'serve'" means it
// only exists while the development server runs, never during a build.
const serveLocalData = {
  name: "serve-local-data",
  apply: "serve",
  configureServer(server) {
    // Runs for every request the browser makes to the development server.
    server.middlewares.use("/local-data", (request, response, next) => {
      // Turn the address into a file path inside LOCAL_DATA_FOLDER, and refuse
      // anything that would step outside it (for example "/local-data/../x").
      const relative = decodeURIComponent(request.url.split("?")[0]);
      const filePath = path.resolve(LOCAL_DATA_FOLDER, "." + relative);
      if (!filePath.startsWith(path.resolve(LOCAL_DATA_FOLDER) + path.sep)) {
        response.statusCode = 403;
        response.end("Not allowed");
        return;
      }
      if (!fs.existsSync(filePath) || !fs.statSync(filePath).isFile()) {
        next(); // not found: let Vite answer with its normal "404"
        return;
      }
      // Send the file as raw bytes. NiiVue unpacks the .gz compression itself,
      // so the browser must not be told it is gzip-encoded.
      response.setHeader("Content-Type", "application/octet-stream");
      fs.createReadStream(filePath).pipe(response);
    });
  },
};

export default defineConfig({
  plugins: [serveLocalData],
  // Session 20: the Results & Methods page reads results/summary.json from
  // the repo, so the development server may read files in site/ and in
  // results/, and nowhere else. (results/ holds numbers and lists only; no
  // scans are ever there.)
  server: {
    fs: { allow: [SITE_FOLDER, RESULTS_FOLDER] },
  },
  // Session 20: the site has three pages. A build packs each of them.
  build: {
    rolldownOptions: {
      input: {
        viewer: path.resolve(SITE_FOLDER, "index.html"),
        results: path.resolve(SITE_FOLDER, "results.html"),
        about: path.resolve(SITE_FOLDER, "about.html"),
      },
    },
  },
});
