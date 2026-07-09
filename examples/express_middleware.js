// Example: Express middleware that scrubs req.body and req.query before your logger sees them.

import express from "express";
import { Shroud, redactMiddleware } from "@shroud/sdk";

const shroud = new Shroud({ apiKey: process.env.SHROUD_KEY });
const app = express();

app.use(express.json());
app.use(
  redactMiddleware({
    shroud,
    fields: ["body", "query"],       // also supports "params" and "headers"
    fallback: "local",               // if the API is down, use local patterns
    skipTypes: ["AMOUNT"],           // keep monetary values for audit
  }),
);

app.post("/tickets", (req, res) => {
  // req.body here has already been redacted
  console.log("new ticket", req.body);
  res.json({ ok: true });
});

app.listen(3000);
