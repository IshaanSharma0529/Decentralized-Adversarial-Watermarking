const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("ProvenanceRegistry", function () {
  let registry, owner, other;

  const wmId = ethers.encodeBytes32String("wm-test-1");
  const sha = ethers.keccak256(ethers.toUtf8Bytes("image-bytes"));
  const phash = ethers.zeroPadValue("0x8f3a5c2e91b4d607", 32);
  const cid = "bafybeigdyrztestcid";

  beforeEach(async function () {
    [owner, other] = await ethers.getSigners();
    const F = await ethers.getContractFactory("ProvenanceRegistry");
    registry = await F.deploy();
  });

  it("registers and looks up a record", async function () {
    await expect(registry.register(wmId, sha, phash, cid))
      .to.emit(registry, "Registered");

    const rec = await registry.lookup(wmId);
    expect(rec.owner).to.equal(owner.address);
    expect(rec.sha256Hash).to.equal(sha);
    expect(rec.pHash).to.equal(phash);
    expect(rec.ipfsCid).to.equal(cid);
    expect(rec.timestamp).to.be.greaterThan(0);
    expect(await registry.exists(wmId)).to.equal(true);
  });

  it("rejects duplicate watermark IDs", async function () {
    await registry.register(wmId, sha, phash, cid);
    await expect(
      registry.connect(other).register(wmId, sha, phash, cid)
    ).to.be.revertedWithCustomError(registry, "AlreadyRegistered");
  });

  it("records disputes when the same pHash is claimed twice", async function () {
    const wmId2 = ethers.encodeBytes32String("wm-test-2");
    await registry.register(wmId, sha, phash, cid);

    await expect(registry.connect(other).register(wmId2, sha, phash, cid))
      .to.emit(registry, "DisputeRecorded")
      .withArgs(phash, wmId, wmId2, other.address);

    const claims = await registry.claimsFor(phash);
    expect(claims).to.deep.equal([wmId, wmId2]);
  });

  it("reverts lookup of unknown IDs", async function () {
    await expect(registry.lookup(wmId)).to.be.revertedWithCustomError(
      registry,
      "NotFound"
    );
  });
});
