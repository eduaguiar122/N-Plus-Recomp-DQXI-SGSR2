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
    code = source.read_text()
    code = replace_once(code, 'static float g_probe_w;', 'static float audit_depth = 0.2f, audit_matrix[4][4];\n'
                        'static int audit_matrix_on;\nstatic float g_probe_w;')
    code = replace_once(code, 'fill(cb, &dep, 1, NULL, 0.2f);', 'fill(cb, &dep, 1, NULL, audit_depth);')
    code = replace_once(code, 'pr.pre_exposure = 1;', 'if (audit_matrix_on) memcpy(pr.clip_to_prev_clip, audit_matrix, sizeof audit_matrix);\n    pr.pre_exposure = 1;')
    code = replace_once(code, 'int main(void)', (here / 'camera_cases.inc').read_text() + '\nint main(void)')
    code = replace_once(code, '    vk_sgsr2_destroy();\n    probe_destroy();', '    audit_camera_cases();\n    vk_sgsr2_destroy();\n    probe_destroy();')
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
                                   'convert activate upscale rcas convert2 upscale2 rcas16;'))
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
        path.write_text(text)
    subprocess.run(['bash', harness / 'run.sh', engine, glslc, output / 'build'], check=True)


if __name__ == '__main__':
    main(*(Path(p).resolve() for p in sys.argv[1:]))
