#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#define LOG_SIZE 0x10000u
struct { char log[LOG_SIZE]; uint32_t guard; } storage;
#define log_text storage.log
static uint32_t log_used;
static void log_line(const char *s)
{
    if (log_used >= LOG_SIZE - 3u) { return; }
    while (*s && log_used < LOG_SIZE - 3u) { log_text[log_used++] = *s++; }
    log_text[log_used++] = '\r'; log_text[log_used++] = '\n';
}
int main(void) { storage.guard=0x12345678; for(int i=0;i<100000;i++)log_line("long repeated test entry"); assert(log_used<LOG_SIZE); assert(storage.guard==0x12345678); puts("PASS USBCLK4 log full: no overflow after 100000 lines"); }
