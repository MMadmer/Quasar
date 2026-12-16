// src/qwen35/q36_main.cpp - quasar-q36: the Qwen3.6 engine path on its own (the same entry point `quasar` switches
// to for a qwen35moe model).
#include "quasar/qwen35/engine.hpp"

int main(int argc, char** argv) { return quasar::qwen35::run(argc, argv); }
