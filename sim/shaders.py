"""Simple metal shader: hemisphere ambient + Lambert sun + Blinn-Phong highlight + fresnel rim.

Normals are flipped toward the viewer in the fragment stage, so thin double-sided shells
(nacelle, casings) light correctly from inside and out regardless of winding.
"""
from ursina import Shader, Vec2, Vec3

SUN_DIRECTION = Vec3(0.45, -0.75, 0.48).normalized()   # direction the light travels (world, y-up)

metal_shader = Shader(language=Shader.GLSL, name='metal_shader', vertex='''#version 150
uniform mat4 p3d_ModelViewProjectionMatrix;
uniform mat4 p3d_ModelMatrix;
in vec4 p3d_Vertex;
in vec3 p3d_Normal;
in vec4 p3d_Color;
in vec2 p3d_MultiTexCoord0;
uniform vec2 texture_scale;
uniform vec2 texture_offset;
out vec2 uv;
out vec3 world_pos;
out vec3 world_normal;
out vec4 vertex_color;

void main() {
    gl_Position = p3d_ModelViewProjectionMatrix * p3d_Vertex;
    world_pos = (p3d_ModelMatrix * p3d_Vertex).xyz;
    world_normal = normalize(mat3(p3d_ModelMatrix) * p3d_Normal);
    vertex_color = p3d_Color;
    uv = p3d_MultiTexCoord0 * texture_scale + texture_offset;
}
''', fragment='''#version 150
uniform vec4 p3d_ColorScale;
uniform sampler2D p3d_Texture0;
uniform vec3 camera_pos;   // set once per frame on the scene root, inherited by everything
uniform vec3 sun_dir;
uniform vec3 sky_color;
uniform vec3 ground_color;
uniform float metallic;
uniform float gloss;
in vec3 world_pos;
in vec3 world_normal;
in vec4 vertex_color;
in vec2 uv;
out vec4 fragment_color;

void main() {
    vec4 base = texture(p3d_Texture0, uv) * vertex_color * p3d_ColorScale;
    vec3 N = normalize(world_normal);
    vec3 V = normalize(camera_pos - world_pos);
    if (dot(N, V) < 0.0) N = -N;
    vec3 L = normalize(-sun_dir);

    float diffuse = max(dot(N, L), 0.0);
    vec3 ambient = mix(ground_color, sky_color, 0.5 + 0.5 * N.y);
    vec3 H = normalize(L + V);
    float spec = pow(max(dot(N, H), 0.0), gloss) * (0.25 + 0.75 * metallic);
    float rim = pow(1.0 - max(dot(N, V), 0.0), 3.0);

    vec3 spec_tint = mix(vec3(1.0), base.rgb, metallic * 0.6);
    vec3 rgb = base.rgb * (ambient + diffuse * vec3(1.0, 0.97, 0.92) * 0.75)
             + spec * spec_tint * 0.9
             + rim * sky_color * 0.18;
    fragment_color = vec4(rgb, base.a);
}
''', default_input={
    'texture_scale': Vec2(1, 1),
    'texture_offset': Vec2(0, 0),
    'sun_dir': SUN_DIRECTION,
    'sky_color': Vec3(0.55, 0.58, 0.64),
    'ground_color': Vec3(0.30, 0.29, 0.28),
    'metallic': 0.8,
    'gloss': 48.0,
})


class ShaderGlobals:
    """Pushes per-frame values (camera position) to every metal_shader user."""

    def __init__(self):
        from ursina import Entity, camera, scene

        def update():
            scene.setShaderInput('camera_pos', camera.world_position)
        self.entity = Entity(update=update)
