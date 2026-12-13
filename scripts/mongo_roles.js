// Server-side version of the role policy in designs/safe_history.py (ROLES).
// NOT part of the measured experiments. Needs a mongod started with authentication:
//   mongosh -u <admin> -p <password> --authenticationDatabase admin scripts/mongo_roles.js
// Then create one user per role, e.g.
//   db.createUser({user: "app", pwd: "...", roles: ["sh_writer"]})
const dbName = "safehistory_db";
const sdb = db.getSiblingDB(dbName);
const cur = { db: dbName, collection: "safe_history_current" };
const his = { db: dbName, collection: "safe_history_history" };

// writer: add history (insert only: no update, no remove), read and update current records
sdb.createRole({
  role: "sh_writer",
  privileges: [
    { resource: his, actions: ["find", "insert"] },
    { resource: cur, actions: ["find", "insert", "update"] },
  ],
  roles: [],
});
// reader and auditor: read only
for (const role of ["sh_reader", "sh_auditor"]) {
  sdb.createRole({
    role,
    privileges: [
      { resource: his, actions: ["find"] },
      { resource: cur, actions: ["find"] },
    ],
    roles: [],
  });
}
