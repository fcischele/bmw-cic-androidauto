/* libusbdi.so.2, the part AAPlugin uses. See ../qnx_abi.h for where the layouts come from. */
#ifndef AAP_USBDI_H
#define AAP_USBDI_H
#include <qnx_abi.h>
#define USB_VERSION 0x0110
#define USBD_VERSION 0x0101
#define USBD_CONNECT_WILDCARD 0xffffffffu
#define USBD_CONNECT_WAIT 60
#define USBD_TIME_INFINITY 0xffffffffu
#define USBD_URB_STATUS_MASK 0xff000000u
#define USBD_STATUS_CMP 0x01000000u
#define URB_DIR_IN 1
#define URB_DIR_OUT 2
#define URB_SHORT_XFER_OK 4
#define USB_TYPE_VENDOR 0x40
#define USB_RECIPIENT_DEVICE 0
#define USB_DESC_ENDPOINT 5
#define USB_ENDPOINT_IN 0x80
#define USB_ATTRIB_BULK 2
#define _USBDI_NFUNCS 3
struct usbd_connection; struct usbd_device; struct usbd_pipe; struct usbd_urb; struct usbd_desc_node;
typedef struct { _uint32 vendor, device, dclass, subclass, protocol; } usbd_device_ident_t;
typedef struct {
    _uint8 path, devno;
    _uint16 generation;
    usbd_device_ident_t ident;
    _uint32 config, iface, alternate;
} usbd_device_instance_t;
typedef struct {
    _uint32 nentries;
    void (*insertion)(struct usbd_connection *, usbd_device_instance_t *);
    void (*removal)(struct usbd_connection *, usbd_device_instance_t *);
    void (*event)(struct usbd_connection *, usbd_device_instance_t *, _uint16);
} usbd_funcs_t;
typedef struct {
    const char *path;
    _uint16 vusb, vusbd;
    _uint32 flags;
    int argc;
    char **argv;
    _uint32 evtbufsz;
    usbd_device_ident_t *ident;
    usbd_funcs_t *funcs;
    _uint16 connect_wait;
    char _a[14];
} usbd_connect_parm_t;
typedef struct {
    _uint16 vusb, vhcd;
    char controller[8];
    _uint32 capabilities;
    _uint8 ndev;
    char _a[19];
} usbd_hcd_info_t;
/* USB standard descriptors */
typedef struct {
    _uint8 bLength, bDescriptorType, bEndpointAddress, bmAttributes;
    _uint16 wMaxPacketSize;
    _uint8 bInterval;
} __attribute__((packed)) usbd_endpoint_descriptor_t;
typedef struct {
    _uint8 bLength, bDescriptorType;
    _uint16 bcdUSB;
    _uint8 bDeviceClass, bDeviceSubClass, bDeviceProtocol, bMaxPacketSize0;
    _uint16 idVendor, idProduct, bcdDevice;
    _uint8 iManufacturer, iProduct, iSerialNumber, bNumConfigurations;
} usbd_device_descriptor_t;
typedef union { usbd_endpoint_descriptor_t endpoint; usbd_device_descriptor_t device; } usbd_descriptors_t;
int usbd_connect(usbd_connect_parm_t *, struct usbd_connection **);
int usbd_disconnect(struct usbd_connection *);
int usbd_attach(struct usbd_connection *, usbd_device_instance_t *, size_t, struct usbd_device **);
int usbd_detach(struct usbd_device *);
int usbd_hcd_info(struct usbd_connection *, usbd_hcd_info_t *);
usbd_device_descriptor_t *usbd_device_descriptor(struct usbd_device *, struct usbd_desc_node **);
void *usbd_interface_descriptor(struct usbd_device *, _uint8, _uint8, _uint8, struct usbd_desc_node **);
usbd_descriptors_t *usbd_parse_descriptors(struct usbd_device *, struct usbd_desc_node *, _uint8, int, struct usbd_desc_node **);
int usbd_open_pipe(struct usbd_device *, usbd_descriptors_t *, struct usbd_pipe **);
int usbd_close_pipe(struct usbd_pipe *);
int usbd_abort_pipe(struct usbd_pipe *);
int usbd_reset_device(struct usbd_device *);
struct usbd_urb *usbd_alloc_urb(struct usbd_urb *);
struct usbd_urb *usbd_free_urb(struct usbd_urb *);
void *usbd_alloc(size_t);
void usbd_free(void *);
int usbd_setup_vendor(struct usbd_urb *, _uint32, _uint16, _uint16, _uint16, _uint16, void *, _uint32);
int usbd_setup_bulk(struct usbd_urb *, _uint32, void *, _uint32);
int usbd_io(struct usbd_urb *, struct usbd_pipe *, void (*)(struct usbd_urb *, struct usbd_pipe *, void *), void *, _uint32);
int usbd_urb_status(struct usbd_urb *, _uint32 *, _uint32 *);
ABI_SIZE(usbd_device_instance_t, 36);
ABI_AT(cp_ident, usbd_connect_parm_t, ident, 24);
ABI_AT(cp_wait, usbd_connect_parm_t, connect_wait, 32);
typedef char abi_cp_size[sizeof(usbd_connect_parm_t) == 48 ? 1 : -1];
ABI_AT(hi_ndev, usbd_hcd_info_t, ndev, 16);
typedef char abi_hi_size[sizeof(usbd_hcd_info_t) == 36 ? 1 : -1];
#endif
