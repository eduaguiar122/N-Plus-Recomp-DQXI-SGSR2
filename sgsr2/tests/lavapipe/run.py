"""Run the private laboratory harness on the N+ 3.7.6 sources, in a fresh directory.

python3 run.py LAB_ROOT PATCHED_NPLUS_ROOT GLSLC OUTPUT_DIRECTORY
Requires a desktop Vulkan implementation, validation layers, headers and a C compiler.
"""
from pathlib import Path
import shutil
import subprocess
import sys


def replace_once(source, before, after):
    if source.count(before) != 1:
        raise ValueError(f'Unexpected laboratory revision at {before!r}')
    return source.replace(before, after)


def main(lab, engine, glslc, output):
    here = Path(__file__).resolve().parent
    harness = output / 'harness'
    output.mkdir(parents=True, exist_ok=True)
    shutil.copytree(lab / 'tests/vk_harness', harness)
    source = harness / 'main.c'
    code = '#define _POSIX_C_SOURCE 200809L\n' + source.read_text()
    code = replace_once(code, 'static float g_probe_w;', 'static float audit_depth = 0.2f, audit_matrix[4][4];\n'
                        'static int audit_matrix_on;\nstatic float g_probe_w;')
    code = replace_once(code, 'fill(cb, &dep, 1, NULL, 0.2f);', 'fill(cb, &dep, 1, NULL, audit_depth);')
    code = replace_once(code, 'pr.pre_exposure = 1;', 'if (audit_matrix_on) memcpy(pr.clip_to_prev_clip, audit_matrix, sizeof audit_matrix);\n    pr.pre_exposure = 1;')
    code = replace_once(code, 'int main(void)', (here / 'camera_cases.inc').read_text() + '\nint main(void)')
    code = replace_once(code, '    vk_sgsr2_destroy();\n    probe_destroy();', '    audit_camera_cases();\n    vk_sgsr2_destroy();\n    probe_destroy();')
    code = replace_once(code, 'static int audit_matrix_on;', '''static int audit_matrix_on;
static int native_mode, native_two_pass;
static float native_rg[4];''')
    code = replace_once(code, 'make_image(&vel, rw, rh, VK_FORMAT_R16G16B16A16_SFLOAT',
                        'make_image(&vel, rw, rh, native_mode ? VK_FORMAT_R16G16_UNORM : VK_FORMAT_R16G16B16A16_SFLOAT')
    code = replace_once(code, 'fill(cb, &vel, 1, zero, 0);', 'fill(cb, &vel, 1, native_mode ? native_rg : zero, 0);')
    code = replace_once(code, 'int ok = m && vk_sgsr2_dispatch_convert',
                        'sm.two_pass = native_two_pass;\n    int ok = m && vk_sgsr2_dispatch_convert')
    code = replace_once(code, 'int main(void)', (here / 'native_cases.inc').read_text() + '\nint main(void)')
    code = replace_once(code, '    audit_camera_cases();', '    audit_camera_cases();\n    audit_native_cases();')
    code = replace_once(code, 'int main(void)', (here / 'midpoint_cases.inc').read_text() + '\nint main(void)')
    code = replace_once(code, 'int main(void) {', 'int main(void) {\n    setenv("DM_VK_SGSR2_FG", "1", 1);')
    code = replace_once(code, '    audit_native_cases();', '    audit_native_cases();\n    check_midpoint();\n    check_midpoint_history();')
    gate = code.index('/* Depth convention gate:')
    end_gate = code.index('/* Reverse-Z scene', gate)
    block = replace_once(code[gate:end_gate], 'k < 2', 'k < 4')
    block = replace_once(block, 'in.depth_is_normal_z = (uint32_t)k; in.depth_reversed = (uint32_t)k;',
                         'in.depth_is_normal_z = (uint32_t[]){0,1,1,2}[k]; '
                         'in.depth_reversed = (uint32_t[]){0,1,2,0}[k];')
    code = code[:gate] + block + code[end_gate:]
    source.write_text(code)
    header = harness / 'gfx_vk.h'
    header.write_text(replace_once(header.read_text(), 'VkPhysicalDeviceProperties props;',
                                   'VkBool32 sgsr2_float16; VkPhysicalDeviceProperties props;'))
    shim = harness / 'shim.c'
    with shim.open('a') as stream:
        stream.write('\n#include <stdlib.h>\nfloat dm_sgsr2_thermal(void) {\n'
                     '    static unsigned i; const float h[] = {-1, .84f, .86f, .80f, .76f, .74f, .83f, .89f};\n'
                     '    return h[i++ % 8];\n}\n')
    runner = harness / 'run.sh'
    runner.write_text(replace_once(runner.read_text(), 'convert activate upscale rcas;',
                                   'convert activate upscale rcas convert2 upscale2 rcas16 midpoint;'))
    # Query and enable the feature explicitly in the Vulkan 1.1 laboratory device.
    for name in ('main.c', 'imglab.c'):
        path = harness / name
        text = replace_once(path.read_text(), 'VkDeviceCreateInfo dci =', """
    const char *fp16_extension = VK_KHR_SHADER_FLOAT16_INT8_EXTENSION_NAME;
    VkPhysicalDeviceShaderFloat16Int8Features half = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_SHADER_FLOAT16_INT8_FEATURES};
    VkPhysicalDeviceFeatures2 query = {VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_FEATURES_2, &half};
    vkGetPhysicalDeviceFeatures2(V.pd, &query);
    V.sgsr2_float16 = half.shaderFloat16;
    VkDeviceCreateInfo dci =""")
        text = replace_once(text, '0, NULL, 0, NULL, &en};',
                            '0, NULL, 0, NULL, &en};\n    if (half.shaderFloat16) { dci.pNext = &half; '
                            'dci.enabledExtensionCount = 1; dci.ppEnabledExtensionNames = &fp16_extension; }')
        if name == 'imglab.c':
            text = replace_once(text, '    test_image_t color, depth;', """
    unsigned out_w = DW, out_h = DH;
    const char *ratio = getenv("IMGLAB_OUTPUT_WIDTH");
    if (ratio) {
        unsigned width = (unsigned)atoi(ratio);
        out_w = (DW * width + 960) / 1920;
        out_h = (DH * width + 960) / 1920;
    }
    test_image_t target = {0};
    if (ratio && !make_image(&target, DW, DH, VK_FORMAT_R16G16B16A16_SFLOAT, 0)) return 2;
    test_image_t color, depth;""")
            text = replace_once(text, 'in.display_width = DW; in.display_height = DH;',
                                'in.display_width = out_w; in.display_height = out_h;')
            text = replace_once(text, '        if (ok && out) probe_record(cb, out, DW, DH);', """
        if (ok && out && ratio) {
            const float clear[4] = {0};
            if (k == 0) fill(cb, &target, 1, clear, 0);
            vk_img_barrier_all(cb);
            VkImageBlit region = {{VK_IMAGE_ASPECT_COLOR_BIT,0,0,1}, {{0,0,0},{out_w,out_h,1}},
                                  {VK_IMAGE_ASPECT_COLOR_BIT,0,0,1}, {{0,0,0},{DW,DH,1}}};
            vkCmdBlitImage(cb, vk_sgsr2_frame_output_image(f), VK_IMAGE_LAYOUT_GENERAL, target.img,
                           VK_IMAGE_LAYOUT_GENERAL, 1, &region, VK_FILTER_LINEAR);
            vk_img_barrier_all(cb);
            out = target.view;
        }
        if (ok && out) probe_record(cb, out, DW, DH);""")
            text = replace_once(text, '    drop_image(&color);', '    if (ratio) drop_image(&target);\n    drop_image(&color);')
        path.write_text(text)
    subprocess.run(['bash', harness / 'run.sh', engine, glslc, output / 'build'], check=True)


if __name__ == '__main__':
    main(*(Path(p).resolve() for p in sys.argv[1:]))
