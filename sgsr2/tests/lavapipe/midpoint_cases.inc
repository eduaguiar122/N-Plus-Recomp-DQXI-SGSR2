// A translated pattern with a known halfway exposure. Each row also exercises
// a different reason to retain the current pixel. Use the production dispatch.
static unsigned char mid_pattern(int x, int y) {
    return (unsigned char)(30 + ((x + 64) * 37 + y * 11) % 180);
}

static void check_midpoint(void) {
    enum { W = 32, H = 9 };
    uint8_t scene[H][W][4], final[H][W][4];
    float history[H][W][4] = {0}, guide[H][W][4] = {0};
    for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
        float old = mid_pattern(x, y) / 255.0f;
        history[y][x][0] = y == 5 ? 0 : old / (1 + old);
        guide[y][x][0] = y == 4 ? 0 : y == 6 ? NAN : 8.0f / W;
        guide[y][x][2] = y == 2;
        guide[y][x][3] = y == 3 ? 200 : 0;
        for (int c = 0; c < 3; c++) {
            scene[y][x][c] = mid_pattern(x - 4, y);
            final[y][x][c] = y == 1 ? 255 : scene[y][x][c];
        }
        final[y][x][3] = scene[y][x][3] = 255;
    }

    test_image_t img[5] = {0};
    staging_t staging[4] = {0};
    VkImageView inputs[4];
    const void *data[4] = {scene, history, guide, final};
    size_t sizes[4] = {sizeof scene, sizeof history, sizeof guide, sizeof final};
    int ok = 1;
    for (int i = 0; i < 5 && ok; i++) {
        VkFormat fmt = i == 1 || i == 2 ? VK_FORMAT_R32G32B32A32_SFLOAT : VK_FORMAT_R8G8B8A8_UNORM;
        ok = make_image_usage(&img[i], W, H, fmt, 0, i == 4 ? VK_IMAGE_USAGE_STORAGE_BIT : 0);
        if (ok && i < 4) {
            inputs[i] = img[i].view;
            ok = stage(&staging[i], data[i], sizes[i]);
        }
    }
    vk_sgsr2_samplers_t sm = {0};
    sm.nearest_edge = mk_sampler(VK_FILTER_NEAREST, VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
    sm.linear_edge = mk_sampler(VK_FILTER_LINEAR, VK_SAMPLER_ADDRESS_MODE_CLAMP_TO_EDGE);
    CHECK(ok, "midpoint synthetic inputs allocated");
    for (int flip = 0; flip < 2 && ok; flip++) {
        VkCommandBuffer cb = begin();
        if (!flip) {
            for (int i = 0; i < 4; i++) upload(cb, &img[i], &staging[i], 1);
            const float zero[4] = {0};
            fill(cb, &img[4], 1, zero, 0);
        }
        vk_img_barrier_all(cb);
        VkBuffer buf; VkDeviceSize off;
        void *mapped = vk_scratch(sizeof(vk_sgsr2_params_t), V.props.limits.minUniformBufferOffsetAlignment, &buf, &off);
        struct { int w, h, flip; float exposure, jitter[2]; } params = {W, H, flip, 1, {0,0}};
        if (mapped) memcpy(mapped, &params, sizeof params);
        ok = mapped && vk_sgsr2_mid_dispatch(cb, buf, off, &sm, inputs, img[4].view, W, H);
        if (ok) probe_record(cb, img[4].view, W, H);
        ok = submit(cb) && ok;
        int rejected_errors = 0, moving = 0;
        double error = 0, hold = 0;
        for (int y = 0; y < H && ok; y++) for (int x = 0; x < W; x++) {
            int sy = flip ? H - y - 1 : y;
            int warped = (sy == 0 || sy >= 7) && x >= 2 && x < W - 2;
            float value = mda_at(W, x, y, 0) * 255;
            if (warped) {
                int ref = mid_pattern(x - 2, sy);
                error += fabs(value - ref);
                hold += abs((int)scene[sy][x][0] - ref);
                moving++;
            } else if (!(fabs(value - final[sy][x][0]) < 0.51)) rejected_errors++;
        }
        CHECK(ok && moving && error / moving <= 1 && hold / moving > 20,
              "midpoint pan flip=%d, MAE in 8-bit levels: guided %.3f, current-frame hold %.3f",
              flip, error / (moving ? moving : 1), hold / (moving ? moving : 1));
        CHECK(ok && !rejected_errors, "HUD, disocclusion, reactive, zero/NaN flow, endpoint mismatch and borders flip=%d: %d wrong pixels", flip, rejected_errors);
    }
    for (int i = 0; i < 4; i++) unstage(&staging[i]);
    for (int i = 0; i < 5; i++) drop_image(&img[i]);
    vkDestroySampler(V.dev, sm.linear_edge, NULL);
    vkDestroySampler(V.dev, sm.nearest_edge, NULL);
}

static void check_midpoint_history(void) {
    vk_sgsr2_destroy();
    setenv("DM_VK_SGSR2_VARIANT", "3cs", 1);
    CHECK(vk_sgsr2_init() && !vk_sgsr2_two_pass_available(), "3CS frame pipeline for guided interpolation");
    enum { W = 64, H = 32 };
    vk_sgsr2_frame_t *frame = vk_sgsr2_frame_create();
    test_image_t color = {0}, depth = {0}, mid = {0};
    int ok = frame && make_image(&color, W, H, VK_FORMAT_R8G8B8A8_UNORM, 0) &&
             make_image(&depth, W, H, VK_FORMAT_D32_SFLOAT, 1) &&
             make_image_usage(&mid, W, H, VK_FORMAT_R8G8B8A8_UNORM, 0, VK_IMAGE_USAGE_STORAGE_BIT);
    double err_mid = 0, err_hold = 0;
    for (int k = 0; ok && k < 5; k++) {
        uint8_t pixels[H][W][4];
        for (int y = 0; y < H; y++) for (int x = 0; x < W; x++) {
            unsigned char value = (uint8_t)(120 + 75 * sin((x - 4*k) * 0.15));
            for (int c = 0; c < 3; c++) pixels[y][x][c] = value;
            pixels[y][x][3] = 255;
        }
        staging_t buf = {0};
        if (!stage(&buf, pixels, sizeof pixels)) { ok = 0; break; }
        VkCommandBuffer cb = begin();
        upload(cb, &color, &buf, !k);
        if (!k) {
            const float zero[4] = {0};
            fill(cb, &depth, 1, zero, 0.5f);
            fill(cb, &mid, 1, zero, 0);
        }
        vk_img_barrier_all(cb);
        vk_sgsr2_frame_inputs_t in = base_inputs(&color, &depth, W, H);
        in.render_width = in.input_width = W;
        in.render_height = in.input_height = H;
        in.sharpness = 0;
        in.clip_to_prev_clip[3][0] = -8.0f / W;
        in.same_camera = 0; in.min_lerp_contribution = 0;
        in.reset_history = k == 4;
        VkImageView scene = VK_NULL_HANDLE;
        ok = vk_sgsr2_process_frame(frame, cb, &in, &scene) && scene;
        int recorded = ok && vk_sgsr2_mid_record(frame, cb, scene, mid.view, W, H, 0);
        CHECK(recorded == (k > 0 && k < 4), "midpoint history admission frame %d (initialization, consecutive pair, reset)", k);
        if (recorded) probe_record(cb, mid.view, W, H);
        ok = submit(cb) && ok;
        if (k == 3 && ok && recorded) {
            for (int x = 8; x < W - 8; x++) {
                double truth = 120 + 75 * sin((x - 4*k + 2) * 0.15);
                err_mid += fabs(mda_at(W, x, H/2, 0) * 255 - truth);
                err_hold += fabs(pixels[H/2][x][0] - truth);
            }
        }
        vk_harness_flush();
        unstage(&buf);
    }
    CHECK(ok && err_hold > 0 && err_mid < err_hold * 0.75,
          "production 3CS depth, camera, history and midpoint pan MAE: guided %.3f, hold %.3f",
          err_mid / (W - 16), err_hold / (W - 16));
    if (frame) vk_sgsr2_frame_destroy(frame);
    drop_image(&mid); drop_image(&depth); drop_image(&color);
}
