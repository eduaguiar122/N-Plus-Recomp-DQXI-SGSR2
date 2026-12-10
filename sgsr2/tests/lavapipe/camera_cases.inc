// Included by the laboratory adapter after convert_probe and mda_at.
static void audit_camera_cases(void) {
    const char *names[] = {"translacao", "rotacao", "fov", "ceu", "profundidade-pequena"};
    for (unsigned k = 0; k < 5; ++k) {
        unsigned w = (k & 1) ? 84 : 100, h = (k & 1) ? 50 : 60;
        const double angle = k == 1 ? 0.17 : 0, cs = cos(angle), sn = sin(angle);
        double zoom = k == 2 ? 1.2 : 1, tx = k == 0 || k >= 3 ? 2 : 0;
        // World point (X,Y,Z,1) projects to (X,Y,3,Z) in the current view.
        float now[16] = {1,0,0,0, 0,1,0,0, 0,0,0,1, 0,0,3,0};
        float prev[16] = {zoom*cs,0,0,-sn, 0,zoom,0,0, zoom*sn,0,0,cs, tx,0,3,0};
        int same;
        audit_depth = k == 3 ? 0 : k == 4 ? 1.e-7f : 0.2f;
        audit_matrix_on = vk_sgsr2_clip_to_prev(now, prev, audit_matrix, &same);
        int ok = audit_matrix_on && convert_probe(1, 150, 90, w, h, 40, 20, 1);
        double sum = 0, peak = 0;
        for (unsigned y = 0; ok && y < h; ++y) for (unsigned x = 0; x < w; ++x) {
            double u = (x + 0.5) * 2 / w - 1, v = 1 - (y + 0.5) * 2 / h;
            // 4x4 foreground expands by one pixel on every side (reverse-Z max).
            double z = (x >= 39 && x <= 44 && y >= 19 && y <= 24) ? 0.6 : audit_depth;
            double prev_z = cs - u * sn;
            double mx = u - (zoom * (cs * u + sn) + tx * z / 3) / prev_z;
            double my = v - zoom * v / prev_z;
            double error = hypot((mda_at(w,x,y,0) - mx) * 960, (mda_at(w,x,y,1) - my) * 540);
            if (!isfinite(error)) ok = 0;
            sum += error;
            peak = fmax(peak, error);
        }
        CHECK(ok && peak < 0.6, "camera %s, %ux%u: 1080p error mean %.6f max %.6f px",
              names[k], w, h, sum / (w*h), peak);
    }
    audit_matrix_on = 0;
    audit_depth = 0.2f;
}
