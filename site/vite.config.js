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
import { defineConfig } from "vite";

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
});
