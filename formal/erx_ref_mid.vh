// loom_erx_ref, the midrange lock (6.13.5, rule 2 in Q_HUNT with
// r >= NREC). No vote: RVOTE, RADJ, RFRQ unchanged. Formal only.
if (r == nrec) begin mn = err; mx = err; end
else if (r < nwalk) begin mn = imin(mn, err); mx = imax(mx, err); end
if (r >= nrec && r < nwalk) begin
  if (r == nrec) begin
    fup = v; fdn = 1 - v;
    if (v) begin u0 = err; u1 = err; end
    else   begin d0 = err; d1 = err; end
  end else begin
    if (v) begin
      if (fup) begin u0 = imin(u0, err); u1 = imax(u1, err); end
      else     begin u0 = err; u1 = err; end
    end else begin
      if (fdn) begin d0 = imin(d0, err); d1 = imax(d1, err); end
      else     begin d0 = err; d1 = err; end
    end
    fup = fup | v; fdn = fdn | (1 - v);
  end
end
if (r == nwalk - 1) begin
  t = mn + mx;
  m = (t >= 0) ? ((t + 1) >>> 1) : -((1 - t) >>> 1);
  wlk = m;
end
