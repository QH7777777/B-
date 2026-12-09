#include "stm32f4xx.h"
#include "link.h"
#include <string.h>

#define RX_SIZE 256U
#define RX_MASK (RX_SIZE - 1U)
typedef struct {
    volatile uint16_t head, tail;
    volatile uint8_t fault;
    volatile uint32_t errors;
    uint8_t data[RX_SIZE];
} RxBuffer;
static RxBuffer hmi_rx, camera_rx;
volatile uint32_t milliseconds;
volatile uint32_t tx_timeouts;

void SysTick_Handler(void) { milliseconds++; }

static void receive_irq(USART_TypeDef *uart, RxBuffer *buffer)
{
    uint32_t status = uart->SR;
    uint16_t next;
    uint8_t value;
    if (!(status & (USART_SR_RXNE | USART_SR_ORE | USART_SR_FE | USART_SR_NE | USART_SR_PE))) return;
    value = (uint8_t)uart->DR;
    if (status & (USART_SR_ORE | USART_SR_FE | USART_SR_NE | USART_SR_PE)) {
        buffer->fault = 1;
        buffer->errors++;
        return;
    }
    if (buffer->fault) return;
    next = (buffer->head + 1U) & RX_MASK;
    if (next == buffer->tail) {
        buffer->fault = 1;
        buffer->errors++;
        return;
    }
    buffer->data[buffer->head] = value;
    __DMB();
    buffer->head = next;
}

void USART2_IRQHandler(void) { receive_irq(USART2, &hmi_rx); }
void USART3_IRQHandler(void) { receive_irq(USART3, &camera_rx); }

static int pop_byte(RxBuffer *buffer, uint8_t *value)
{
    if (buffer->head == buffer->tail) return 0;
    *value = buffer->data[buffer->tail];
    __DMB();
    buffer->tail = (buffer->tail + 1U) & RX_MASK;
    return 1;
}

static void recover_rx(RxBuffer *buffer, void (*reset_parser)(void))
{
    if (!buffer->fault) return;
    __disable_irq();
    buffer->tail = buffer->head;
    reset_parser();
    buffer->fault = 0;
    __enable_irq();
}

static void uart_write(USART_TypeDef *uart, const uint8_t *data, unsigned length)
{
    uint32_t start = milliseconds;
    unsigned index;
    for (index = 0; index < length; index++) {
        while (!(uart->SR & USART_SR_TXE)) {
            if ((uint32_t)(milliseconds - start) >= 30) {
                tx_timeouts++;
                return;
            }
        }
        uart->DR = data[index];
    }
}

void link_send_camera(const char *text)
{
    uart_write(USART3, (const uint8_t *)text, strlen(text));
}

void link_show_result(char letter)
{
    uint8_t command[] = {'t','1','.','t','x','t','=','"','-','-','"',0xFF,0xFF,0xFF};
    if (letter >= 'A' && letter <= 'E') {
        command[8] = (uint8_t)letter;
        command[9] = '"';
        command[10] = 0xFF;
        uart_write(USART2, command, sizeof(command) - 1U);
    } else {
        uart_write(USART2, command, sizeof(command));
    }
}

static void uart_pins(GPIO_TypeDef *port, unsigned tx, unsigned rx)
{
    unsigned pin;
    for (pin = tx; pin <= rx; pin++) {
        port->MODER = (port->MODER & ~(3UL << (pin * 2))) | (2UL << (pin * 2));
        port->OTYPER &= ~(1UL << pin);
        port->OSPEEDR |= 2UL << (pin * 2);
        port->PUPDR = (port->PUPDR & ~(3UL << (pin * 2))) | (1UL << (pin * 2));
        port->AFR[pin / 8] = (port->AFR[pin / 8] & ~(15UL << ((pin % 8) * 4))) | (7UL << ((pin % 8) * 4));
    }
}

static void hardware_init(void)
{
    /* Official SystemInit leaves SYSCLK and APB1 on HSI, 16 MHz. */
    SystemCoreClockUpdate();
    SysTick_Config(SystemCoreClock / 1000U);
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIOAEN | RCC_AHB1ENR_GPIOCEN;
    RCC->APB1ENR |= RCC_APB1ENR_USART2EN | RCC_APB1ENR_USART3EN;
    (void)RCC->APB1ENR;
    uart_pins(GPIOA, 2, 3);
    uart_pins(GPIOC, 10, 11);
    USART2->BRR = 139U;
    USART3->BRR = 139U;
    USART2->CR1 = USART_CR1_TE | USART_CR1_RE | USART_CR1_RXNEIE | USART_CR1_UE;
    USART3->CR1 = USART_CR1_TE | USART_CR1_RE | USART_CR1_RXNEIE | USART_CR1_UE;
    NVIC_SetPriority(USART2_IRQn, 2);
    NVIC_SetPriority(USART3_IRQn, 3);
    NVIC_EnableIRQ(USART2_IRQn);
    NVIC_EnableIRQ(USART3_IRQn);
}

int main(void)
{
    uint8_t value;
    uint32_t last_refresh = 0;
    hardware_init();
    for (;;) {
        link_poll(milliseconds);
        recover_rx(&hmi_rx, link_reset_hmi);
        while (pop_byte(&hmi_rx, &value)) link_hmi_byte(value);
        recover_rx(&camera_rx, link_reset_camera);
        while (pop_byte(&camera_rx, &value)) link_camera_byte(value);
        /* Periodic refresh also handles a screen powered on after the MCU. */
        if ((uint32_t)(milliseconds - last_refresh) >= 1000) {
            last_refresh = milliseconds;
            link_show_result(recognized_letter);
        }
    }
}

