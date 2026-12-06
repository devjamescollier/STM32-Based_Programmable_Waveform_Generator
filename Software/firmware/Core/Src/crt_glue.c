/**
  * @file  crt_glue.c
  * @brief Linking with -nostartfiles keeps newlib's crt0 (and the exit/stdio code it drags in)
  *        out of the image; ST's Reset_Handler is the entry point. __libc_init_array still calls
  *        _init(), normally provided by crti.o: an empty one is sufficient (no C++ / .init code).
  */
void _init(void);
void _init(void)
{
}
