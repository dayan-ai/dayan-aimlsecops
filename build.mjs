import fs from "node:fs";
const domain=process.env.VERCEL_PROJECT_PRODUCTION_URL || "dayan-aimlsecops.vercel.app";
fs.mkdirSync("dist",{recursive:true});
for (const file of ["index.html","dayan.bib"]) fs.writeFileSync("dist/"+file,fs.readFileSync(file,"utf8").replaceAll("dayan-aimlsecops.vercel.app",domain));
fs.copyFileSync("dayan.pdf","dist/dayan.pdf");
