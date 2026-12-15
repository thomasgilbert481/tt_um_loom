// loom_erx_ref, rule 2's proportional detector (6.13.5 "Phase detector"):
// Q_HUNT with r < NREC, and Q_SFD / Q_DATA with OCT = 0. Included inside
// loom_erx_ref's sample loop; formal only.
if (ph == Q_HUNT) begin
  k = (r <= 1) ? 16 : (r <= 7) ? 32 : (r <= 15) ? 64 : (r <= 23) ? 128 : 256;
  f = 0;
end else begin
  k = (ph == Q_SFD) ? 1024 : 2048;
  f = (ph == Q_SFD) ? ((frq + 256) >>> 9) : ((frq + 128) >>> 8);
end
vs = vote + 16 * err + f;
if (vs >= k)       begin adj = 1;  vote = imin(vs - k, k - 1); end
else if (vs <= -k) begin adj = -1; vote = imax(vs + k, 1 - k); end
else                     vote = vs;
if (ph == Q_DATA && !oct && !foff) frq = sat8191(frq + err);
