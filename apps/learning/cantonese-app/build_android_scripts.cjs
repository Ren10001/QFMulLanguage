"use strict";

const fs = require("node:fs");
const path = require("node:path");

const [assets, typescriptPath] = process.argv.slice(2);
const bundledCompilers = [];
const editorRoots = [process.env.LOCALAPPDATA];
if (process.env.USERPROFILE) editorRoots.push(path.join(process.env.USERPROFILE, "AppData", "Local"));
for (const root of editorRoots.filter(Boolean)) {
  for (const editor of ["Microsoft VS Code", "cursor"]) {
    bundledCompilers.push(path.join(root, "Programs", editor, "resources", "app",
      "extensions", "node_modules", "typescript", "lib", "typescript.js"));
  }
}
const compiler = typescriptPath ? path.resolve(typescriptPath) : bundledCompilers.find(file => fs.existsSync(file));
const ts = require(compiler || "typescript");
const template = fs.readFileSync(path.join(assets, "index.html"), "utf8");
for (const [, script] of template.matchAll(/<script defer src="([^"]+)"/g)) {
  // The bank is already a JavaScript data literal and needs no transformations.
  if (script === "reading-bank.js") continue;
  const file = path.join(assets, script);
  let source = fs.readFileSync(file, "utf8");
  if (script === "vendor/to-jyutping.js") {
    // TypeScript lowers private fields after a standalone super() statement.
    source = source.replace(/(constructor\([^)]*\)\{super\(\)),(?=this\.)/g, "$1;");
  }
  const {outputText, diagnostics} = ts.transpileModule(source, {
    fileName: script,
    compilerOptions: {target: ts.ScriptTarget.ES2018, module: ts.ModuleKind.None},
    reportDiagnostics: true
  });
  if (diagnostics.length) {
    const messages = diagnostics.map(issue => ts.flattenDiagnosticMessageText(issue.messageText, "\n"));
    throw new Error(`${script}: ${messages.join("\n")}`);
  }
  fs.writeFileSync(file, outputText);
}
console.log("Android scripts compiled to ES2018 for older WebViews.");
