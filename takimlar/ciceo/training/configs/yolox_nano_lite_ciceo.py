# YOLOX-nano-lite (TI), 13 sınıf, 416x416, ciceo iç mekân veri seti.
#
# TI edgeai-mmdetection'daki yolox_nano_lite.py üzerine kuruludur. Ayarlar ortam
# değişkenleriyle değiştirilebilir (mmengine `{{$AD:varsayilan}}` sözdizimi); betik:
# training/egitim.sh
#   TENSORLAB   edgeai-tensorlab klasörü
#   VERI        veri kökü (images/, annotations/ ve siniflar.txt içerir)
#   ONEGITIM    TI'nin COCO'da önceden eğittiği nano-lite ağırlıkları (.pth)
#   EPOK        toplam epoch;  SON_EPOK  mozaiksiz son epoch sayısı
#   BATCH       batch boyutu;  LR  öğrenme oranı;  ISCI  dataloader işçi sayısı
_base_ = '{{$TENSORLAB:/home/ciceoo/edgeai-tensorlab}}/edgeai-mmdetection/configs_edgeailite/yolox/yolox_nano_lite.py'

# Sıra test-seti/siniflar.txt ile aynı olmalı (sınıf no = sıra).
siniflar = ('door', 'stairs', 'window', 'bookshelf', 'table', 'chair', 'sofa', 'monitor',
            'printer', 'trash_can', 'notice_board', 'painting', 'potted_plant')
metainfo = dict(classes=siniflar)

veri_kok = '{{$VERI:/home/ciceoo/veri}}/'
load_from = '{{$ONEGITIM:/home/ciceoo/egitim/onegitim/yolox_nano_lite_416x416_20220214_checkpoint.pth}}'

img_scale = (416, 416)  # genişlik, yükseklik
max_epochs = {{'$EPOK:60'}}
num_last_epochs = {{'$SON_EPOK:10'}}
batch = {{'$BATCH:32'}}
base_lr = {{'$LR:0.005'}}  # TI: 0.01 @ batch 64 -> batch 32 için 0.005
isci = {{'$ISCI:8'}}

model = dict(
    # Eğitimde giriş boyu 320-512 arasında rastgele değişir; hedef 416.
    data_preprocessor=dict(batch_augments=[
        dict(type='BatchSyncRandomResize', random_size_range=(320, 512), size_divisor=32, interval=10)
    ]),
    bbox_head=dict(num_classes=len(siniflar)))

backend_args = None
train_pipeline = [
    dict(type='Mosaic', img_scale=img_scale, pad_val=114.0),
    dict(type='RandomAffine', scaling_ratio_range=(0.5, 1.5),
         border=(-img_scale[0] // 2, -img_scale[1] // 2)),
    dict(type='YOLOXHSVRandomAug'),
    dict(type='RandomFlip', prob=0.5),
    # Son epoch'larda Mosaic/RandomAffine kapanır (YOLOXModeSwitchHook); o zaman bunlar çalışır.
    dict(type='Resize', scale=img_scale, keep_ratio=True),
    dict(type='Pad', pad_to_square=True, pad_val=dict(img=(114.0, 114.0, 114.0))),
    dict(type='FilterAnnotations', min_gt_bbox_wh=(1, 1), keep_empty=False),
    dict(type='PackDetInputs'),
]
test_pipeline = [
    dict(type='LoadImageFromFile', backend_args=backend_args),
    dict(type='Resize', scale=img_scale, keep_ratio=True),
    dict(type='Pad', pad_to_square=True, pad_val=dict(img=(114.0, 114.0, 114.0))),
    dict(type='LoadAnnotations', with_bbox=True),
    dict(type='PackDetInputs',
         meta_keys=('img_id', 'img_path', 'ori_shape', 'img_shape', 'scale_factor')),
]

train_dataloader = dict(
    batch_size=batch,
    num_workers=isci,
    persistent_workers=True,
    dataset=dict(
        type='MultiImageMixDataset',
        dataset=dict(
            type='CocoDataset',
            data_root=veri_kok,
            metainfo=metainfo,
            ann_file='annotations/instances_train.json',
            data_prefix=dict(img='images/train/'),
            pipeline=[
                dict(type='LoadImageFromFile', backend_args=backend_args),
                dict(type='LoadAnnotations', with_bbox=True),
            ],
            filter_cfg=dict(filter_empty_gt=False, min_size=32),
            backend_args=backend_args),
        pipeline=train_pipeline))
val_dataloader = dict(
    batch_size=batch,
    num_workers=isci,
    persistent_workers=True,
    dataset=dict(
        type='CocoDataset',
        data_root=veri_kok,
        metainfo=metainfo,
        ann_file='annotations/instances_val.json',
        data_prefix=dict(img='images/val/'),
        test_mode=True,
        pipeline=test_pipeline,
        backend_args=backend_args))
test_dataloader = val_dataloader

val_evaluator = dict(
    type='CocoMetric',
    ann_file=veri_kok + 'annotations/instances_val.json',
    metric='bbox',
    classwise=True,  # sınıf başına AP de yazılır
    backend_args=backend_args)
test_evaluator = val_evaluator

# Taban config'teki zamanlayıcı 300 epoch'a göre hesaplanmış; kendi epoch sayımıza göre yeniden tanımla.
train_cfg = dict(max_epochs=max_epochs, val_interval={{'$VAL_ARALIK:5'}})
optim_wrapper = dict(optimizer=dict(lr=base_lr))
# ısınma: en çok 5 epoch (kısa denemede 1); sonra kosinüs; mozaiksiz son epoch'larda sabit.
isinma = min(5, max(1, max_epochs // 4))
kosinus_son = max(isinma + 1, max_epochs - num_last_epochs)
param_scheduler = [
    dict(type='mmdet.QuadraticWarmupLR', by_epoch=True, begin=0, end=isinma, convert_to_iter_based=True),
    dict(type='CosineAnnealingLR', eta_min=base_lr * 0.05, begin=isinma, T_max=kosinus_son - isinma,
         end=kosinus_son, by_epoch=True, convert_to_iter_based=True),
]
if kosinus_son < max_epochs:
    param_scheduler.append(dict(type='ConstantLR', by_epoch=True, factor=1, begin=kosinus_son, end=max_epochs))
custom_hooks = [
    dict(type='YOLOXModeSwitchHook', num_last_epochs=num_last_epochs, priority=48),
    dict(type='SyncNormHook', priority=48),
    dict(type='EMAHook', ema_type='ExpMomentumEMA', momentum=0.0001, update_buffers=True, priority=49),
]
default_hooks = dict(
    logger=dict(interval=50),
    checkpoint=dict(interval={{'$VAL_ARALIK:5'}}, max_keep_ckpts=2, save_best='coco/bbox_mAP_50', rule='greater'),
)
auto_scale_lr = dict(enable=False, base_batch_size=64)
