// R16G16_UNORM synthesized independently in texel units, read after production convert.
// Compare UV displacements in render pixels, including Vulkan's downward screen Y.
static void audit_native_cases(void) {
    const unsigned w = 84, h = 50, x = 60, y = 15;
    const int shifts[][2] = {{7, -3}, {-5, 4}, {0, 0}, {0, 0}};
    vk_sgsr2_destroy();
    setenv("DM_VK_SGSR2_VARIANT", "2cs", 1);
    CHECK(vk_sgsr2_init() && vk_sgsr2_two_pass_available(), "native field: both convert pipelines available");
    native_mode = 1;
    for (native_two_pass = 0; native_two_pass <= 1; ++native_two_pass) {
        for (unsigned k = 0; k < 4; ++k) {
            const int clear = k == 3;
            double dx = shifts[k][0], dy = shifts[k][1];
            native_rg[0] = clear ? 0 : (32767.0 / 65535.0 + 0.499 * dx / w);
            native_rg[1] = clear ? 0 : (32767.0 / 65535.0 - 0.499 * dy / h);
            // Previous clip doubles x,y. Only the clear texel should select this camera.
            if (clear) { dx = w * 0.5 - (x + 0.5); dy = h * 0.5 - (y + 0.5); }
            int ok = convert_probe(1, 150, 90, w, h, 40, 20, 2);
            double error = ok ? hypot(mda_at(w,x,y,0)*w*0.5 - dx,
                                     -mda_at(w,x,y,1)*h*0.5 - dy) : INFINITY;
            CHECK(ok && error < 0.01, "native %dCS case %u: error %.6f render px",
                  native_two_pass ? 2 : 3, k, error);
        }
    }
    native_mode = native_two_pass = 0;
    unsetenv("DM_VK_SGSR2_VARIANT");
}
