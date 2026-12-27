const fs = require("node:fs");
exports.prepare = async (_, {nextRelease: {version}}) => {
  if (!/^\d+\.\d+\.\d+(-[a-zA-Z0-9.-]+)?$/.test(version)) throw Error("Unexpected release tag");
  const width = 70 + version.length*8;
  fs.writeFileSync("docs/assets/release.svg", `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="20" role="img" aria-label="Release v${version}">
  <rect width="100%" height="20" rx="3" fill="#22755f"/>
  <path fill="#394554" d="M3 0H53V20H3Q0 20 0 17V3Q0 0 3 0"/>
  <g fill="#fff" font-family="Verdana,sans-serif" font-size="11" text-anchor="middle">
    <text x="26" y="14">release</text><text x="${(width+53)/2}" y="14">v${version}</text>
  </g>
</svg>\n`);
};
