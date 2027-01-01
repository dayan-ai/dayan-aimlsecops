import fs from "node:fs";
const domain=process.env.VERCEL_PROJECT_PRODUCTION_URL || "dayan-aimlsecops.vercel.app";
fs.mkdirSync("dist",{recursive:true});
for (const file of ["index.html","dayan.bib"]) fs.writeFileSync("dist/"+file,fs.readFileSync(file,"utf8").replaceAll("dayan-aimlsecops.vercel.app",domain));
fs.copyFileSync("dayan.pdf","dist/dayan.pdf");
const demo=fs.readFileSync("demo.html","utf8");
const data=JSON.parse(fs.readFileSync("demo-data.json","utf8"));
fs.writeFileSync("dist/demo.html",demo.replace("DEMO_PAYLOAD",JSON.stringify(data).replaceAll("<","\\u003c")));
fs.cpSync("supplement","dist/supplement",{recursive:true});
