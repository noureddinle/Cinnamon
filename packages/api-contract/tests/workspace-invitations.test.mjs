import assert from "node:assert/strict";
import test from "node:test";
import {
  inviteWorkspaceMemberContract,
  listWorkspaceInvitationsContract,
} from "@software/api-contract";

const invitation = {
  id: "11111111-1111-4111-8111-111111111111",
  workspaceId: "22222222-2222-4222-8222-222222222222",
  email: "member@example.com",
  role: "member",
  invitedByUserId: null,
  expiresAt: "2026-10-29T12:00:00Z",
  acceptedAt: null,
  revokedAt: null,
  createdAt: "2026-10-28T12:00:00Z",
};

const responses = [
  {
    name: "invite member",
    parse: (item) => inviteWorkspaceMemberContract.response.parse(item),
  },
  {
    name: "list invitations",
    parse: (item) => listWorkspaceInvitationsContract.response.parse({
      items: [item],
      page: { nextCursor: null, hasMore: false },
    }).items[0],
  },
];

for (const response of responses) {
  test(`${response.name} accepts an invitation without its token hash`, () => {
    assert.deepEqual(response.parse(invitation), invitation);
  });

  test(`${response.name} removes a supplied token hash`, () => {
    const parsed = response.parse({ ...invitation, tokenHash: "a".repeat(64) });
    assert.deepEqual(parsed, invitation);
    assert.equal(Object.hasOwn(parsed, "tokenHash"), false);
  });

  for (const expiresAt of ["2026-10-27T12:00:00Z", invitation.createdAt]) {
    test(`${response.name} rejects expiry ${expiresAt}`, () => {
      assert.throws(
        () => response.parse({ ...invitation, expiresAt }),
        (error) => error.issues.some((issue) => issue.path.at(-1) === "expiresAt"),
      );
    });
  }
}
