shader_type canvas_item;
// Карта с обвесом переливается плёнкой, как коллекционная. Обычный свет ложится сверху.
varying vec2 at;
uniform float turn = 0.0;
void vertex() { at = VERTEX / vec2(104.0, 146.0); }
void fragment() {
	float t = at.x * 1.1 + at.y * 0.8 + turn + TIME * 0.12;
	vec3 rain = 0.5 + 0.5 * cos(6.283 * (vec3(t) * 1.6 + vec3(0.0, 0.33, 0.67)));
	float band = pow(0.5 + 0.5 * sin(t * 9.0 - TIME * 0.8), 3.0);
	COLOR.rgb += rain * band * (0.07 + 0.30 * dot(COLOR.rgb, vec3(0.33)));
}
