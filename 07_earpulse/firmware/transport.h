#ifndef EP_TX_H
#define EP_TX_H
#include "snn.h"
enum { ADV_BYTES=39 };
void make_adv(uint8_t p[ADV_BYTES],const uint8_t mac[6],const uint8_t report[EP_LEN]);
int send_mail(const uint8_t data[EP_LEN]);
int factory_enable_mailbox(void);
/* Platform I2C operations, 7-bit address. A zero-length write sends address and STOP only. */
int bus_write(uint8_t slave,const uint8_t *data,unsigned length);
int bus_read(uint8_t slave,uint16_t reg,uint8_t *data,unsigned length);
void delay_us(unsigned us);
#endif
