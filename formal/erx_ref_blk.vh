// loom_erx_ref, the block detectors (6.13.5, rule 2 in Q_SFD and Q_DATA
// with OCT = 1). F is RFRQ before the run. Formal only.
f = frq;                                              // F
if (ph == Q_DATA) begin
  if (v) begin
    if (bk == 0 || !fup) begin u0 = err; u1 = err; end
    else begin u0 = imin(u0, err); u1 = imax(u1, err); end
  end else begin
    if (bk == 0 || !fdn) begin d0 = err; d1 = err; end
    else begin d0 = imin(d0, err); d1 = imax(d1, err); end
  end
end
if (bk == 0) begin
  mn = err; mx = err;
  if (ph == Q_DATA) begin fup = v; fdn = 1 - v; end
end else begin
  mn = imin(mn, err); mx = imax(mx, err);
  if (ph == Q_DATA) begin fup = fup | v; fdn = fdn | (1 - v); end
end
bk = (bk + 1) % ((ph == Q_SFD) ? 8 : 16);
d = 0; hit = 0;
if (bk == 0) begin                                    // a block end
  t = mn + mx;
  if (ph == Q_DATA) begin
    tu = u0 + u1; td = d0 + d1;
    if (fup && fdn) dov = dov + ((8 * (tu - td) - dov + 8) >>> 4);
    else begin
      dc = (dov + 8) >>> 4;
      if (fup) t = t - dc;
      else     t = t + dc;
    end
    d = 256 * t;
    if (!foff) frq = sat8191(f + 64 * t);
  end else
    d = (iabs(t) <= 6) ? 256 * t : 0;
  hit = (t > 0 && mx == pb - pm) || (t < 0 && mn == pa + 1 - pm);
`ifndef ERX_012
  if (ph == Q_SFD && iabs(t) > 6) hit = 0;            // draft 0.11
`endif
end
if (hit) begin adj = isgn(t); vote = 0; end
else begin
  k  = (ph == Q_SFD) ? 1024 : 2048;
  vs = vote + d + ((ph == Q_SFD) ? ((f + 256) >>> 9) : ((f + 128) >>> 8));
  if (vs >= k)       begin adj = 1;  vote = imin(vs - k, k - 1); end
  else if (vs <= -k) begin adj = -1; vote = imax(vs + k, 1 - k); end
  else                     vote = vs;
end
