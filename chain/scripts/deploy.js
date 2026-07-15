const { ethers, network } = require("hardhat");
const fs = require("fs");
const path = require("path");

async function main() {
  const F = await ethers.getContractFactory("ProvenanceRegistry");
  const registry = await F.deploy();
  await registry.waitForDeployment();

  const address = await registry.getAddress();
  console.log(`ProvenanceRegistry deployed to ${address} on ${network.name}`);

  const out = { network: network.name, address, deployedAt: new Date().toISOString() };
  const file = path.join(__dirname, `../deployments/${network.name}.json`);
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(file, JSON.stringify(out, null, 2));
  console.log(`wrote ${file}`);
}

main().catch((e) => {
  console.error(e);
  process.exit(1);
});
