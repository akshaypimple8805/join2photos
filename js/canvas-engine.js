/*!
 * Join2Photos - Zero-Dependency Client-Side Canvas & PDF Engine
 * Exports UMD: window.Join2PhotosEngine (Browser) / module.exports (Node)
 */
(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.Join2PhotosEngine = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  'use strict';

  var MAX_CANVAS_DIM = 3200;
  var DEFAULT_MAX_EDGE = 2000;

  var SIG_PRESETS = {
    'ssc-upsc': { width: 560, height: 960, photoRatio: 0.74, gap: 10, padding: 18 },
    'passport-id': { width: 800, height: 1000, photoRatio: 0.75, gap: 12, padding: 20 },
    'rtps-govt': { width: 500, height: 650, photoRatio: 0.72, gap: 8, padding: 14 }
  };

  var PAPER_SIZES_PT = {
    'a4-portrait': { w: 595.28, h: 841.89 },
    'a4-landscape': { w: 841.89, h: 595.28 },
    'letter-portrait': { w: 612, h: 792 },
    'letter': { w: 612, h: 792 },
    'us-letter': { w: 612, h: 792 },
    'id-actual': { w: 595.28, h: 841.89 }
  };

  function clamp(val, min, max) {
    return Math.max(min, Math.min(max, val));
  }

  function normRot(deg) {
    var r = ((Math.round(Number(deg) || 0) % 360) + 360) % 360;
    if (r === 90 || r === 180 || r === 270) return r;
    return 0;
  }

  function getSourceDims(img, rot) {
    if (!img) {
      return { natW: 0, natH: 0, effW: 0, effH: 0 };
    }
    var natW = Number(img.naturalWidth || img.videoWidth || img.width || 0);
    var natH = Number(img.naturalHeight || img.videoHeight || img.height || 0);
    if (natW <= 0 || natH <= 0) {
      return { natW: 0, natH: 0, effW: 0, effH: 0 };
    }
    var r = normRot(rot);
    var swapped = r === 90 || r === 270;
    return {
      natW: natW,
      natH: natH,
      effW: swapped ? natH : natW,
      effH: swapped ? natW : natH
    };
  }

  function computeCoverCrop(srcW, srcH, boxW, boxH) {
    if (srcW <= 0 || srcH <= 0 || boxW <= 0 || boxH <= 0) {
      return { cropX: 0, cropY: 0, cropW: srcW || 1, cropH: srcH || 1 };
    }
    var srcRatio = srcW / srcH;
    var boxRatio = boxW / boxH;
    if (Math.abs(srcRatio - boxRatio) < 0.0005) {
      return { cropX: 0, cropY: 0, cropW: srcW, cropH: srcH };
    }
    if (srcRatio > boxRatio) {
      var cropW = srcH * boxRatio;
      return {
        cropX: (srcW - cropW) / 2,
        cropY: 0,
        cropW: cropW,
        cropH: srcH
      };
    }
    var cropH = srcW / boxRatio;
    return {
      cropX: 0,
      cropY: (srcH - cropH) / 2,
      cropW: srcW,
      cropH: cropH
    };
  }

  function fitContainRect(srcW, srcH, boxX, boxY, boxW, boxH) {
    if (srcW <= 0 || srcH <= 0 || boxW <= 0 || boxH <= 0) {
      return { x: boxX, y: boxY, w: boxW, h: boxH };
    }
    var scale = Math.min(boxW / srcW, boxH / srcH);
    var w = srcW * scale;
    var h = srcH * scale;
    return {
      x: boxX + (boxW - w) / 2,
      y: boxY + (boxH - h) / 2,
      w: w,
      h: h
    };
  }

  function parseAspectRatio(aspect) {
    if (!aspect || aspect === 'auto') return null;
    if (aspect === '1:1') return 1;
    if (aspect === '4:5') return 4 / 5;
    if (aspect === '16:9') return 16 / 9;
    var parts = String(aspect).split(':');
    if (parts.length === 2) {
      var a = parseFloat(parts[0]);
      var b = parseFloat(parts[1]);
      if (a > 0 && b > 0) return a / b;
    }
    return null;
  }

  /**
   * Pure deterministic layout engine.
   * Computes exact canvas size, slot rects, and source crop rects in Node or Browser.
   */
  function computeLayout(imgA, imgB, opts) {
    var o = opts || {};
    var layout = o.layout || 'horizontal';
    var sizeMode = o.sizeMode || 'match-auto';
    var rotA = normRot(o.rotA);
    var rotB = normRot(o.rotB);
    var flipA = Boolean(o.flipA);
    var flipB = Boolean(o.flipB);
    var gap = clamp(Math.round(Number(o.gap != null ? o.gap : 12)), 0, 120);
    var radius = clamp(Math.round(Number(o.radius != null ? o.radius : 0)), 0, 120);
    var bgColor = o.bgColor || '#ffffff';
    var badgePos = o.badgePos || 'none';
    var labelA = typeof o.labelA === 'string' ? o.labelA.trim() : '';
    var labelB = typeof o.labelB === 'string' ? o.labelB.trim() : '';
    var maxEdge = clamp(Number(o.outputMaxWidth || o.maxEdge || DEFAULT_MAX_EDGE), 200, MAX_CANVAS_DIM);
    var maxCanvasDim = clamp(Number(o.outputMaxWidth || o.maxCanvasDim || MAX_CANVAS_DIM), 300, 4800);
    var sigPreset = o.sigPreset || 'custom';
    var baAspect = o.baAspect || 'auto';

    var dA = getSourceDims(imgA, rotA);
    var dB = getSourceDims(imgB, rotB);
    var hasA = dA.effW > 0 && dA.effH > 0;
    var hasB = dB.effW > 0 && dB.effH > 0;

    var wA = hasA ? dA.effW : 800;
    var hA = hasA ? dA.effH : 600;
    var wB = hasB ? dB.effW : 800;
    var hB = hasB ? dB.effH : 600;

    var padding = (o.padding != null && o.padding !== '')
      ? clamp(Math.round(Number(o.padding)), 0, 200)
      : (layout === 'square-frame' || layout === 'id-card' ? Math.max(24, gap) : Math.round(gap * 0.75));

    var estCaptionH = (layout === 'sig-vertical' || layout === 'sig-horizontal')
      ? 34
      : clamp(Math.round(Math.max(wA, wB, 900) * 0.052), 56, 98);
    var captionBarH = (badgePos === 'bottom-bar' && (labelA || labelB)) ? estCaptionH : 0;

    var canvasW = 1200;
    var canvasH = 800;
    var slotA = null;
    var slotB = null;

    if (layout === 'blend') {
      // Blend / Double-Exposure / Overlay 2 Photos
      var bTargetW = clamp(Math.max(wA, wB), 400, maxEdge);
      var bTargetH = Math.round(bTargetW * (hA / Math.max(1, wA)));
      if (sizeMode === 'original') {
        bTargetW = clamp(Math.max(wA, wB), 200, maxCanvasDim);
        bTargetH = clamp(Math.max(hA, hB), 200, maxCanvasDim);
      } else if (sizeMode === 'cover-crop') {
        bTargetH = bTargetW;
      }
      var bRawW = bTargetW + padding * 2;
      var bRawH = bTargetH + padding * 2 + captionBarH;
      if (bRawW > maxCanvasDim || bRawH > maxCanvasDim) {
        var bScale = Math.min(
          (maxCanvasDim - padding * 2) / Math.max(1, bTargetW),
          (maxCanvasDim - padding * 2 - captionBarH) / Math.max(1, bTargetH)
        );
        bTargetW = Math.max(100, Math.round(bTargetW * bScale));
        bTargetH = Math.max(100, Math.round(bTargetH * bScale));
      }
      canvasW = bTargetW + padding * 2;
      canvasH = bTargetH + padding * 2 + captionBarH;
      var cBlendA = computeCoverCrop(wA, hA, bTargetW, bTargetH);
      var cBlendB = computeCoverCrop(wB, hB, bTargetW, bTargetH);
      if (sizeMode === 'original') {
        var fBlendA = fitContainRect(wA, hA, padding, padding, bTargetW, bTargetH);
        var fBlendB = fitContainRect(wB, hB, padding, padding, bTargetW, bTargetH);
        slotA = { x: fBlendA.x, y: fBlendA.y, w: fBlendA.w, h: fBlendA.h, cropX: 0, cropY: 0, cropW: wA, cropH: hA, fitMode: 'contain' };
        slotB = { x: fBlendB.x, y: fBlendB.y, w: fBlendB.w, h: fBlendB.h, cropX: 0, cropY: 0, cropW: wB, cropH: hB, fitMode: 'contain' };
      } else {
        slotA = { x: padding, y: padding, w: bTargetW, h: bTargetH, cropX: cBlendA.cropX, cropY: cBlendA.cropY, cropW: cBlendA.cropW, cropH: cBlendA.cropH, fitMode: 'cover' };
        slotB = { x: padding, y: padding, w: bTargetW, h: bTargetH, cropX: cBlendB.cropX, cropY: cBlendB.cropY, cropW: cBlendB.cropW, cropH: cBlendB.cropH, fitMode: 'cover' };
      }
    } else if (layout === 'square-frame') {
      canvasW = Number(o.targetWidth || 1200);
      canvasH = Number(o.targetHeight || 1200);
      var innerW = Math.max(100, canvasW - padding * 2);
      var innerH = Math.max(100, canvasH - padding * 2 - captionBarH);

      // Decide side-by-side vs top-and-bottom inside 1:1 square
      var halfHW = Math.max(40, (innerW - gap) / 2);
      var halfVH = Math.max(40, (innerH - gap) / 2);

      var areaHoriz =
        fitContainRect(wA, hA, 0, 0, halfHW, innerH).w * fitContainRect(wA, hA, 0, 0, halfHW, innerH).h +
        fitContainRect(wB, hB, 0, 0, halfHW, innerH).w * fitContainRect(wB, hB, 0, 0, halfHW, innerH).h;
      var areaVert =
        fitContainRect(wA, hA, 0, 0, innerW, halfVH).w * fitContainRect(wA, hA, 0, 0, innerW, halfVH).h +
        fitContainRect(wB, hB, 0, 0, innerW, halfVH).w * fitContainRect(wB, hB, 0, 0, innerW, halfVH).h;

      var useVert = o.squareDirection === 'vertical'
        ? true
        : (o.squareDirection === 'horizontal'
          ? false
          : (sizeMode !== 'cover-crop' && areaVert > areaHoriz * 1.04));

      var boxA, boxB;
      if (useVert) {
        boxA = { x: padding, y: padding, w: innerW, h: halfVH };
        boxB = { x: padding, y: padding + halfVH + gap, w: innerW, h: halfVH };
      } else {
        boxA = { x: padding, y: padding, w: halfHW, h: innerH };
        boxB = { x: padding + halfHW + gap, y: padding, w: halfHW, h: innerH };
      }

      if (sizeMode === 'cover-crop') {
        var cSqA = computeCoverCrop(wA, hA, boxA.w, boxA.h);
        var cSqB = computeCoverCrop(wB, hB, boxB.w, boxB.h);
        slotA = { x: boxA.x, y: boxA.y, w: boxA.w, h: boxA.h, cropX: cSqA.cropX, cropY: cSqA.cropY, cropW: cSqA.cropW, cropH: cSqA.cropH, fitMode: 'cover' };
        slotB = { x: boxB.x, y: boxB.y, w: boxB.w, h: boxB.h, cropX: cSqB.cropX, cropY: cSqB.cropY, cropW: cSqB.cropW, cropH: cSqB.cropH, fitMode: 'cover' };
      } else {
        var fSqA = fitContainRect(wA, hA, boxA.x, boxA.y, boxA.w, boxA.h);
        var fSqB = fitContainRect(wB, hB, boxB.x, boxB.y, boxB.w, boxB.h);
        slotA = { x: fSqA.x, y: fSqA.y, w: fSqA.w, h: fSqA.h, cropX: 0, cropY: 0, cropW: wA, cropH: hA, fitMode: 'contain' };
        slotB = { x: fSqB.x, y: fSqB.y, w: fSqB.w, h: fSqB.h, cropX: 0, cropY: 0, cropW: wB, cropH: hB, fitMode: 'contain' };
      }
    } else if (layout === 'id-card') {
      // CR80 standard ID card proportions (85.6mm x 54mm -> 1011 x 638 at 300 DPI)
      var cardW = 1011;
      var cardH = 638;
      var idPad = o.padding != null ? padding : Math.max(36, gap);
      canvasW = cardW + idPad * 2;
      canvasH = cardH * 2 + gap + idPad * 2 + captionBarH;
      var idBoxA = { x: idPad, y: idPad, w: cardW, h: cardH };
      var idBoxB = { x: idPad, y: idPad + cardH + gap, w: cardW, h: cardH };

      if (sizeMode === 'cover-crop') {
        var cIdA = computeCoverCrop(wA, hA, idBoxA.w, idBoxA.h);
        var cIdB = computeCoverCrop(wB, hB, idBoxB.w, idBoxB.h);
        slotA = { x: idBoxA.x, y: idBoxA.y, w: idBoxA.w, h: idBoxA.h, cropX: cIdA.cropX, cropY: cIdA.cropY, cropW: cIdA.cropW, cropH: cIdA.cropH, fitMode: 'cover' };
        slotB = { x: idBoxB.x, y: idBoxB.y, w: idBoxB.w, h: idBoxB.h, cropX: cIdB.cropX, cropY: cIdB.cropY, cropW: cIdB.cropW, cropH: cIdB.cropH, fitMode: 'cover' };
      } else {
        var fIdA = fitContainRect(wA, hA, idBoxA.x, idBoxA.y, idBoxA.w, idBoxA.h);
        var fIdB = fitContainRect(wB, hB, idBoxB.x, idBoxB.y, idBoxB.w, idBoxB.h);
        slotA = { x: fIdA.x, y: fIdA.y, w: fIdA.w, h: fIdA.h, cropX: 0, cropY: 0, cropW: wA, cropH: hA, fitMode: 'contain' };
        slotB = { x: fIdB.x, y: fIdB.y, w: fIdB.w, h: fIdB.h, cropX: 0, cropY: 0, cropW: wB, cropH: hB, fitMode: 'contain' };
      }
    } else if (layout === 'sig-vertical' && sigPreset !== 'custom' && SIG_PRESETS[sigPreset]) {
      var sp = SIG_PRESETS[sigPreset];
      var sGap = o.gap != null ? Math.min(gap, 40) : sp.gap;
      var sPad = o.padding != null ? Math.min(padding, 48) : sp.padding;
      canvasW = Number(o.targetWidth || sp.width);
      canvasH = Number(o.targetHeight || sp.height);
      var sInnerW = Math.max(60, canvasW - sPad * 2);
      var sInnerH = Math.max(60, canvasH - sPad * 2 - sGap - captionBarH);
      var photoBoxH = Math.round(sInnerH * sp.photoRatio);
      var sigBoxH = Math.max(30, sInnerH - photoBoxH);

      var sBoxA = { x: sPad, y: sPad, w: sInnerW, h: photoBoxH };
      var sBoxB = { x: sPad, y: sPad + photoBoxH + sGap, w: sInnerW, h: sigBoxH };

      if (sizeMode === 'cover-crop') {
        var cSigA = computeCoverCrop(wA, hA, sBoxA.w, sBoxA.h);
        slotA = { x: sBoxA.x, y: sBoxA.y, w: sBoxA.w, h: sBoxA.h, cropX: cSigA.cropX, cropY: cSigA.cropY, cropW: cSigA.cropW, cropH: cSigA.cropH, fitMode: 'cover' };
      } else {
        var fSigA = fitContainRect(wA, hA, sBoxA.x, sBoxA.y, sBoxA.w, sBoxA.h);
        slotA = { x: fSigA.x, y: fSigA.y, w: fSigA.w, h: fSigA.h, cropX: 0, cropY: 0, cropW: wA, cropH: hA, fitMode: 'contain' };
      }
      var fSigB = fitContainRect(wB, hB, sBoxB.x, sBoxB.y, sBoxB.w, sBoxB.h);
      slotB = { x: fSigB.x, y: fSigB.y, w: fSigB.w, h: fSigB.h, cropX: 0, cropY: 0, cropW: wB, cropH: hB, fitMode: 'contain' };
    } else {
      // Standard horizontal / vertical / ba-side / ba-stack / sig-vertical (custom) / sig-horizontal
      var isVert = layout === 'vertical' || layout === 'ba-stack' || layout === 'sig-vertical';
      var isSigHoriz = layout === 'sig-horizontal';
      var aspectNum = (layout === 'ba-side' || layout === 'ba-stack') ? parseAspectRatio(baAspect) : null;

      if (aspectNum) {
        // Fixed aspect ratio Before/After canvas
        var baseW = 1440;
        var baseH = Math.round(baseW / aspectNum);
        if (baseH > 1800) {
          baseH = 1800;
          baseW = Math.round(baseH * aspectNum);
        }
        canvasW = baseW;
        canvasH = baseH;
        var baInW = Math.max(80, canvasW - padding * 2);
        var baInH = Math.max(80, canvasH - padding * 2 - captionBarH);
        var baBoxA, baBoxB;
        if (isVert) {
          var halfBaH = Math.max(40, (baInH - gap) / 2);
          baBoxA = { x: padding, y: padding, w: baInW, h: halfBaH };
          baBoxB = { x: padding, y: padding + halfBaH + gap, w: baInW, h: halfBaH };
        } else {
          var halfBaW = Math.max(40, (baInW - gap) / 2);
          baBoxA = { x: padding, y: padding, w: halfBaW, h: baInH };
          baBoxB = { x: padding + halfBaW + gap, y: padding, w: halfBaW, h: baInH };
        }
        if (sizeMode === 'original') {
          var fBaA = fitContainRect(wA, hA, baBoxA.x, baBoxA.y, baBoxA.w, baBoxA.h);
          var fBaB = fitContainRect(wB, hB, baBoxB.x, baBoxB.y, baBoxB.w, baBoxB.h);
          slotA = { x: fBaA.x, y: fBaA.y, w: fBaA.w, h: fBaA.h, cropX: 0, cropY: 0, cropW: wA, cropH: hA, fitMode: 'contain' };
          slotB = { x: fBaB.x, y: fBaB.y, w: fBaB.w, h: fBaB.h, cropX: 0, cropY: 0, cropW: wB, cropH: hB, fitMode: 'contain' };
        } else {
          var cBaA = computeCoverCrop(wA, hA, baBoxA.w, baBoxA.h);
          var cBaB = computeCoverCrop(wB, hB, baBoxB.w, baBoxB.h);
          slotA = { x: baBoxA.x, y: baBoxA.y, w: baBoxA.w, h: baBoxA.h, cropX: cBaA.cropX, cropY: cBaA.cropY, cropW: cBaA.cropW, cropH: cBaA.cropH, fitMode: 'cover' };
          slotB = { x: baBoxB.x, y: baBoxB.y, w: baBoxB.w, h: baBoxB.h, cropX: cBaB.cropX, cropY: cBaB.cropY, cropW: cBaB.cropW, cropH: cBaB.cropH, fitMode: 'cover' };
        }
      } else if (!isVert) {
        // Horizontal layout
        var drawWA, drawHA, drawWB, drawHB;
        var cropA = { cropX: 0, cropY: 0, cropW: wA, cropH: hA };
        var cropB = { cropX: 0, cropY: 0, cropW: wB, cropH: hB };
        var fitHMode = 'contain';

        if (sizeMode === 'cover-crop') {
          var tileH = clamp(Math.max(hA, hB), 200, maxEdge);
          var tileW = Math.round(tileH * ((wA / hA + wB / hB) / 2));
          tileW = clamp(tileW, 200, Math.floor((maxCanvasDim - padding * 2 - gap) / 2));
          drawWA = tileW;
          drawHA = tileH;
          drawWB = tileW;
          drawHB = tileH;
          cropA = computeCoverCrop(wA, hA, tileW, tileH);
          cropB = computeCoverCrop(wB, hB, tileW, tileH);
          fitHMode = 'cover';
        } else if (sizeMode === 'original') {
          drawWA = wA;
          drawHA = hA;
          drawWB = wB;
          drawHB = hB;
        } else {
          // match-auto: match heights cleanly
          var targetH = clamp(Math.max(hA, hB), 100, maxEdge);
          if (isSigHoriz) {
            drawHA = targetH;
            drawWA = Math.round(targetH * (wA / hA));
            drawHB = targetH;
            drawWB = Math.round(targetH * (wB / hB));
          } else {
            drawHA = targetH;
            drawWA = Math.round(targetH * (wA / hA));
            drawHB = targetH;
            drawWB = Math.round(targetH * (wB / hB));
          }
        }

        var rowH = Math.max(drawHA, drawHB);
        var rawW = drawWA + drawWB + gap + padding * 2;
        var rawH = rowH + padding * 2 + captionBarH;
        var downScale = 1;
        if (rawW > maxCanvasDim || rawH > maxCanvasDim) {
          downScale = Math.min(
            (maxCanvasDim - padding * 2 - gap) / Math.max(1, drawWA + drawWB),
            (maxCanvasDim - padding * 2 - captionBarH) / Math.max(1, rowH)
          );
          downScale = clamp(downScale, 0.05, 1);
        }

        drawWA = Math.max(1, Math.round(drawWA * downScale));
        drawHA = Math.max(1, Math.round(drawHA * downScale));
        drawWB = Math.max(1, Math.round(drawWB * downScale));
        drawHB = Math.max(1, Math.round(drawHB * downScale));
        if (sizeMode === 'match-auto') {
          var alignedH = Math.min(drawHA, drawHB);
          drawHA = alignedH;
          drawHB = alignedH;
        }
        rowH = Math.max(drawHA, drawHB);
        canvasW = Math.max(1, drawWA + drawWB + gap + padding * 2);
        canvasH = Math.max(1, rowH + padding * 2 + captionBarH);

        slotA = {
          x: padding,
          y: padding + Math.round((rowH - drawHA) / 2),
          w: drawWA,
          h: drawHA,
          cropX: cropA.cropX,
          cropY: cropA.cropY,
          cropW: cropA.cropW,
          cropH: cropA.cropH,
          fitMode: fitHMode
        };
        slotB = {
          x: padding + drawWA + gap,
          y: padding + Math.round((rowH - drawHB) / 2),
          w: drawWB,
          h: drawHB,
          cropX: cropB.cropX,
          cropY: cropB.cropY,
          cropW: cropB.cropW,
          cropH: cropB.cropH,
          fitMode: fitHMode
        };
      } else {
        // Vertical layout
        var vDrawWA, vDrawHA, vDrawWB, vDrawHB;
        var vCropA = { cropX: 0, cropY: 0, cropW: wA, cropH: hA };
        var vCropB = { cropX: 0, cropY: 0, cropW: wB, cropH: hB };
        var vFitMode = 'contain';

        if (sizeMode === 'cover-crop') {
          var vTileW = clamp(Math.max(wA, wB), 200, maxEdge);
          var vTileH = Math.round(vTileW / ((wA / hA + wB / hB) / 2));
          vTileH = clamp(vTileH, 200, Math.floor((maxCanvasDim - padding * 2 - gap - captionBarH) / 2));
          vDrawWA = vTileW;
          vDrawHA = vTileH;
          vDrawWB = vTileW;
          vDrawHB = vTileH;
          vCropA = computeCoverCrop(wA, hA, vTileW, vTileH);
          vCropB = computeCoverCrop(wB, hB, vTileW, vTileH);
          vFitMode = 'cover';
        } else if (sizeMode === 'original') {
          vDrawWA = wA;
          vDrawHA = hA;
          vDrawWB = wB;
          vDrawHB = hB;
        } else {
          // match-auto: match widths cleanly
          var targetW = clamp(Math.max(wA, wB), 100, maxEdge);
          vDrawWA = targetW;
          vDrawHA = Math.round(targetW * (hA / wA));
          vDrawWB = targetW;
          if (layout === 'sig-vertical') {
            vDrawHB = Math.min(Math.round(targetW * (hB / wB)), Math.round(vDrawHA * 0.45));
          } else {
            vDrawHB = Math.round(targetW * (hB / wB));
          }
        }

        var colW = Math.max(vDrawWA, vDrawWB);
        var vRawW = colW + padding * 2;
        var vRawH = vDrawHA + vDrawHB + gap + padding * 2 + captionBarH;
        var vScale = 1;
        if (vRawW > maxCanvasDim || vRawH > maxCanvasDim) {
          vScale = Math.min(
            (maxCanvasDim - padding * 2) / Math.max(1, colW),
            (maxCanvasDim - padding * 2 - gap - captionBarH) / Math.max(1, vDrawHA + vDrawHB)
          );
          vScale = clamp(vScale, 0.05, 1);
        }

        vDrawWA = Math.max(1, Math.round(vDrawWA * vScale));
        vDrawHA = Math.max(1, Math.round(vDrawHA * vScale));
        vDrawWB = Math.max(1, Math.round(vDrawWB * vScale));
        vDrawHB = Math.max(1, Math.round(vDrawHB * vScale));
        if (sizeMode === 'match-auto') {
          var alignedW = Math.min(vDrawWA, vDrawWB);
          vDrawWA = alignedW;
          vDrawWB = alignedW;
        }
        colW = Math.max(vDrawWA, vDrawWB);
        canvasW = Math.max(1, colW + padding * 2);
        canvasH = Math.max(1, vDrawHA + vDrawHB + gap + padding * 2 + captionBarH);

        slotA = {
          x: padding + Math.round((colW - vDrawWA) / 2),
          y: padding,
          w: vDrawWA,
          h: vDrawHA,
          cropX: vCropA.cropX,
          cropY: vCropA.cropY,
          cropW: vCropA.cropW,
          cropH: vCropA.cropH,
          fitMode: vFitMode
        };
        slotB = {
          x: padding + Math.round((colW - vDrawWB) / 2),
          y: padding + vDrawHA + gap,
          w: vDrawWB,
          h: vDrawHB,
          cropX: vCropB.cropX,
          cropY: vCropB.cropY,
          cropW: vCropB.cropW,
          cropH: vCropB.cropH,
          fitMode: vFitMode
        };
      }
    }

    slotA.srcW = wA;
    slotA.srcH = hA;
    slotA.natW = hasA ? dA.natW : wA;
    slotA.natH = hasA ? dA.natH : hA;
    slotA.rot = rotA;
    slotA.flipH = flipA;
    slotA.label = labelA;
    slotA.hasImage = hasA;

    slotB.srcW = wB;
    slotB.srcH = hB;
    slotB.natW = hasB ? dB.natW : wB;
    slotB.natH = hasB ? dB.natH : hB;
    slotB.rot = rotB;
    slotB.flipH = flipB;
    slotB.label = labelB;
    slotB.hasImage = hasB;

    return {
      width: Math.max(1, Math.round(canvasW)),
      height: Math.max(1, Math.round(canvasH)),
      layout: layout,
      sizeMode: sizeMode,
      bgColor: bgColor,
      gap: gap,
      padding: padding,
      radius: radius,
      badgePos: badgePos,
      captionBarHeight: captionBarH,
      slotA: slotA,
      slotB: slotB
    };
  }

  /**
   * Auto paper-whitener filter for photographed paper signatures.
   * Converts off-white / gray paper background into pure #ffffff while keeping dark ink sharp.
   */
  function applySignatureCleaner(imageData, threshold) {
    if (!imageData || !imageData.data) return imageData;
    var data = imageData.data;
    var thr = clamp(Number(threshold != null ? threshold : 175), 80, 245);
    var softLow = Math.max(40, thr - 28);
    var len = data.length;

    for (var i = 0; i < len; i += 4) {
      var r = data[i];
      var g = data[i + 1];
      var b = data[i + 2];
      var a = data[i + 3];
      if (a === 0) continue;

      var maxC = r > g ? (r > b ? r : b) : (g > b ? g : b);
      var minC = r < g ? (r < b ? r : b) : (g < b ? g : b);
      var chroma = maxC - minC;
      var lum = 0.299 * r + 0.587 * g + 0.114 * b;

      if (lum >= thr || (lum >= thr - 16 && chroma < 28)) {
        data[i] = 255;
        data[i + 1] = 255;
        data[i + 2] = 255;
      } else if (lum > softLow && chroma < 36) {
        var t = (lum - softLow) / Math.max(1, thr - softLow);
        var factor = t * t;
        data[i] = Math.round(r + (255 - r) * factor);
        data[i + 1] = Math.round(g + (255 - g) * factor);
        data[i + 2] = Math.round(b + (255 - b) * factor);
      } else {
        // Deepen dark ink slightly for crisp legibility
        data[i] = Math.max(0, Math.round(r * 0.88));
        data[i + 1] = Math.max(0, Math.round(g * 0.88));
        data[i + 2] = Math.max(0, Math.round(b * 0.88));
      }
    }
    return imageData;
  }

  function traceRoundedRect(ctx, x, y, w, h, r) {
    var rad = Math.min(r, w / 2, h / 2);
    ctx.beginPath();
    if (rad <= 0) {
      ctx.rect(x, y, w, h);
      ctx.closePath();
      return;
    }
    ctx.moveTo(x + rad, y);
    ctx.lineTo(x + w - rad, y);
    ctx.quadraticCurveTo(x + w, y, x + w, y + rad);
    ctx.lineTo(x + w, y + h - rad);
    ctx.quadraticCurveTo(x + w, y + h, x + w - rad, y + h);
    ctx.lineTo(x + rad, y + h);
    ctx.quadraticCurveTo(x, y + h, x, y + h - rad);
    ctx.lineTo(x, y + rad);
    ctx.quadraticCurveTo(x, y, x + rad, y);
    ctx.closePath();
  }

  function cleanSignatureSource(img, threshold) {
    if (typeof document === 'undefined' || !img) return img;
    var w = Number(img.naturalWidth || img.width || 0);
    var h = Number(img.naturalHeight || img.height || 0);
    if (w <= 0 || h <= 0) return img;
    var c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    var cx = c.getContext('2d');
    if (!cx) return img;
    cx.drawImage(img, 0, 0, w, h);
    try {
      var id = cx.getImageData(0, 0, w, h);
      applySignatureCleaner(id, threshold);
      cx.putImageData(id, 0, 0);
      return c;
    } catch (e) {
      return img;
    }
  }

  var FILTER_CSS_MAP = {
    none: 'none',
    bright: 'brightness(1.09) contrast(1.05) saturate(1.06)',
    bw: 'grayscale(1) contrast(1.12)',
    warm: 'sepia(0.24) saturate(1.16) brightness(1.03)',
    contrast: 'contrast(1.22) saturate(1.12)'
  };

  function getFilterCss(preset) {
    return FILTER_CSS_MAP[preset] || 'none';
  }

  function drawSlotImage(ctx, img, slot, radius, isEmptyBg, filterCss, globalAlpha, blendComp) {
    ctx.save();
    traceRoundedRect(ctx, slot.x, slot.y, slot.w, slot.h, radius);
    ctx.clip();

    if (!img || !slot.hasImage) {
      ctx.fillStyle = isEmptyBg || '#f4efe6';
      ctx.fillRect(slot.x, slot.y, slot.w, slot.h);
      ctx.restore();
      return;
    }

    if (typeof globalAlpha === 'number') {
      ctx.globalAlpha = clamp(globalAlpha, 0, 1);
    }
    if (blendComp) {
      ctx.globalCompositeOperation = blendComp;
    }
    if (filterCss && filterCss !== 'none' && 'filter' in ctx) {
      ctx.filter = filterCss;
    }

    var scaleX = slot.w / Math.max(1, slot.cropW);
    var scaleY = slot.h / Math.max(1, slot.cropH);
    var dx = (slot.srcW / 2 - (slot.cropX + slot.cropW / 2)) * scaleX;
    var dy = (slot.srcH / 2 - (slot.cropY + slot.cropH / 2)) * scaleY;

    ctx.translate(slot.x + slot.w / 2 + dx, slot.y + slot.h / 2 + dy);
    ctx.scale(scaleX, scaleY);
    if (slot.flipH) {
      ctx.scale(-1, 1);
    }
    if (slot.rot) {
      ctx.rotate((slot.rot * Math.PI) / 180);
    }
    ctx.imageSmoothingEnabled = true;
    ctx.imageSmoothingQuality = 'high';
    ctx.drawImage(img, -slot.natW / 2, -slot.natH / 2, slot.natW, slot.natH);
    ctx.restore();
  }

  function drawBadgePill(ctx, text, x, y, maxW, fontPx) {
    if (!text) return;
    ctx.save();
    var fs = clamp(fontPx || 28, 16, 62);
    ctx.font = '700 ' + fs + 'px system-ui, -apple-system, Segoe UI, sans-serif';
    var padX = Math.round(fs * 0.65);
    var padY = Math.round(fs * 0.38);
    var metrics = ctx.measureText(text);
    var pillW = Math.min(maxW, Math.ceil(metrics.width) + padX * 2);
    var pillH = Math.ceil(fs * 1.15) + padY * 2;
    ctx.fillStyle = 'rgba(24, 18, 14, 0.78)';
    traceRoundedRect(ctx, x, y, pillW, pillH, Math.round(pillH / 2));
    ctx.fill();
    ctx.fillStyle = '#ffffff';
    ctx.textBaseline = 'middle';
    ctx.fillText(text, x + padX, y + pillH / 2 + 1, Math.max(20, pillW - padX * 2));
    ctx.restore();
  }

  function drawBottomCaptions(ctx, plan) {
    var yBase = plan.height - plan.captionBarHeight;
    ctx.save();
    var isDark = plan.bgColor === '#111111' || plan.bgColor === '#151210';
    ctx.fillStyle = isDark ? '#f7f2eb' : '#1f1a16';
    var fs = clamp(Math.round(plan.captionBarHeight * 0.48), 18, 46);
    ctx.font = '700 ' + fs + 'px system-ui, -apple-system, Segoe UI, sans-serif';
    ctx.textBaseline = 'middle';
    ctx.textAlign = 'center';
    var cy = yBase + plan.captionBarHeight / 2;
    if (plan.slotA.label) {
      ctx.fillText(plan.slotA.label, plan.slotA.x + plan.slotA.w / 2, cy, plan.slotA.w);
    }
    if (plan.slotB.label) {
      ctx.fillText(plan.slotB.label, plan.slotB.x + plan.slotB.w / 2, cy, plan.slotB.w);
    }
    ctx.restore();
  }

  /**
   * Renders full combined image onto target HTMLCanvasElement.
   */
  function renderComposition(canvas, imgA, imgB, opts) {
    var o = opts || {};
    var plan = computeLayout(imgA, imgB, o);
    if (!canvas) return plan;

    canvas.width = plan.width;
    canvas.height = plan.height;
    var ctx = canvas.getContext('2d');
    if (!ctx) return plan;

    ctx.clearRect(0, 0, plan.width, plan.height);
    if (plan.bgColor && plan.bgColor !== 'transparent') {
      ctx.fillStyle = plan.bgColor;
      ctx.fillRect(0, 0, plan.width, plan.height);
    }

    var drawB = imgB;
    if (o.sigWhiten && imgB) {
      drawB = cleanSignatureSource(imgB, o.sigThreshold != null ? o.sigThreshold : 175);
    }

    if (o.splitMode && imgA && drawB) {
      // Interactive Before/After split overlay on the canvas
      var splitPct = clamp(Number(o.splitPercent != null ? o.splitPercent : 50), 2, 98);
      var box = {
        x: plan.padding,
        y: plan.padding,
        w: Math.max(40, plan.width - plan.padding * 2),
        h: Math.max(40, plan.height - plan.padding * 2 - plan.captionBarHeight)
      };
      var splitX = box.x + (box.w * splitPct) / 100;
      var cA = computeCoverCrop(plan.slotA.srcW, plan.slotA.srcH, box.w, box.h);
      var cB = computeCoverCrop(plan.slotB.srcW, plan.slotB.srcH, box.w, box.h);

      var fullSlotA = {
        x: box.x, y: box.y, w: box.w, h: box.h,
        cropX: cA.cropX, cropY: cA.cropY, cropW: cA.cropW, cropH: cA.cropH,
        srcW: plan.slotA.srcW, srcH: plan.slotA.srcH,
        natW: plan.slotA.natW, natH: plan.slotA.natH,
        rot: plan.slotA.rot, flipH: plan.slotA.flipH, hasImage: true
      };
      var fullSlotB = {
        x: box.x, y: box.y, w: box.w, h: box.h,
        cropX: cB.cropX, cropY: cB.cropY, cropW: cB.cropW, cropH: cB.cropH,
        srcW: plan.slotB.srcW, srcH: plan.slotB.srcH,
        natW: plan.slotB.natW, natH: plan.slotB.natH,
        rot: plan.slotB.rot, flipH: plan.slotB.flipH, hasImage: true
      };

      ctx.save();
      ctx.beginPath();
      ctx.rect(box.x, box.y, splitX - box.x, box.h);
      ctx.clip();
      drawSlotImage(ctx, imgA, fullSlotA, plan.radius);
      ctx.restore();

      ctx.save();
      ctx.beginPath();
      ctx.rect(splitX, box.y, box.x + box.w - splitX, box.h);
      ctx.clip();
      drawSlotImage(ctx, drawB, fullSlotB, plan.radius);
      ctx.restore();

      // Split divider line
      ctx.save();
      ctx.strokeStyle = '#ffffff';
      ctx.lineWidth = Math.max(2, Math.round(plan.width * 0.003));
      ctx.beginPath();
      ctx.moveTo(splitX, box.y);
      ctx.lineTo(splitX, box.y + box.h);
      ctx.stroke();
      ctx.restore();

      if (plan.badgePos === 'top-corners') {
        var bFont = clamp(Math.round(plan.width * 0.032), 18, 52);
        if (plan.slotA.label) {
          drawBadgePill(ctx, plan.slotA.label, box.x + 14, box.y + 14, box.w * 0.4, bFont);
        }
        if (plan.slotB.label) {
          ctx.save();
          ctx.font = '700 ' + bFont + 'px system-ui, -apple-system, Segoe UI, sans-serif';
          var estW = Math.min(box.w * 0.4, Math.ceil(ctx.measureText(plan.slotB.label).width) + Math.round(bFont * 1.3));
          ctx.restore();
          drawBadgePill(ctx, plan.slotB.label, box.x + box.w - estW - 14, box.y + 14, box.w * 0.4, bFont);
        }
      } else if (plan.badgePos === 'bottom-bar') {
        drawBottomCaptions(ctx, {
          width: plan.width,
          height: plan.height,
          bgColor: plan.bgColor,
          captionBarHeight: plan.captionBarHeight,
          slotA: { x: box.x, w: box.w / 2, label: plan.slotA.label },
          slotB: { x: box.x + box.w / 2, w: box.w / 2, label: plan.slotB.label }
        });
      }
      return plan;
    }

    var filterCss = getFilterCss(o.filterPreset);

    if (plan.layout === 'blend') {
      drawSlotImage(ctx, imgA, plan.slotA, plan.radius, null, filterCss, 1, 'source-over');
      var mixAlpha = o.blendOpacity != null ? clamp(Number(o.blendOpacity), 0.05, 1) : 0.55;
      var compOp = o.blendMode || 'source-over';
      drawSlotImage(ctx, drawB, plan.slotB, plan.radius, null, filterCss, mixAlpha, compOp);
      if (plan.badgePos === 'top-corners') {
        var bFontMix = clamp(Math.round(plan.width * 0.032), 18, 52);
        if (plan.slotA.label) drawBadgePill(ctx, plan.slotA.label, plan.slotA.x + 14, plan.slotA.y + 14, plan.slotA.w * 0.42, bFontMix);
        if (plan.slotB.label) drawBadgePill(ctx, plan.slotB.label, plan.slotA.x + plan.slotA.w - 160, plan.slotA.y + 14, plan.slotA.w * 0.42, bFontMix);
      } else if (plan.badgePos === 'bottom-bar') {
        drawBottomCaptions(ctx, plan);
      }
      return plan;
    }

    drawSlotImage(ctx, imgA, plan.slotA, plan.radius, null, filterCss);
    drawSlotImage(ctx, drawB, plan.slotB, plan.radius, null, filterCss);

    if (plan.badgePos === 'top-corners') {
      var fontSize = clamp(Math.round(plan.width * 0.032), 18, 52);
      if (plan.slotA.label) {
        drawBadgePill(ctx, plan.slotA.label, plan.slotA.x + 12, plan.slotA.y + 12, plan.slotA.w - 24, fontSize);
      }
      if (plan.slotB.label) {
        drawBadgePill(ctx, plan.slotB.label, plan.slotB.x + 12, plan.slotB.y + 12, plan.slotB.w - 24, fontSize);
      }
    } else if (plan.badgePos === 'bottom-bar') {
      drawBottomCaptions(ctx, plan);
    }

    return plan;
  }

  function canvasToBlobAsync(canvas, mime, quality, customToBlobFn) {
    if (typeof customToBlobFn === 'function') {
      return Promise.resolve(customToBlobFn(canvas, mime, quality));
    }
    return new Promise(function (resolve, reject) {
      if (!canvas || typeof canvas.toBlob !== 'function') {
        reject(new Error('Canvas toBlob unavailable'));
        return;
      }
      canvas.toBlob(function (blob) {
        if (blob) {
          resolve(blob);
        } else {
          reject(new Error('Canvas encoding returned empty blob'));
        }
      }, mime, quality);
    });
  }

  function createScaledCanvas(srcCanvas, targetW, targetH) {
    if (typeof document === 'undefined') {
      return { width: targetW, height: targetH, _scaleFrom: srcCanvas };
    }
    var c = document.createElement('canvas');
    c.width = targetW;
    c.height = targetH;
    var cx = c.getContext('2d');
    if (cx) {
      cx.imageSmoothingEnabled = true;
      cx.imageSmoothingQuality = 'high';
      cx.drawImage(srcCanvas, 0, 0, targetW, targetH);
    }
    return c;
  }

  /**
   * Exact Target KB Binary Search Encoder.
   * Iterates quality (initQuality down to 0.12) and proportional downscaling
   * so output blob size is strictly <= maxKB * 1024 bytes when maxKB > 0.
   */
  function encodeToTargetKB(canvas, mime, maxKB, initQuality, customToBlobFn) {
    var fmt = mime || 'image/jpeg';
    var qStart = clamp(Number(initQuality != null ? initQuality : 0.92), 0.12, 0.95);
    var limitKB = Number(maxKB || 0);
    var maxBytes = limitKB > 0 ? Math.floor(limitKB * 1024) : 0;

    function runScale(workCanvas, scale) {
      return canvasToBlobAsync(workCanvas, fmt, qStart, customToBlobFn).then(function (firstBlob) {
        if (!maxBytes || firstBlob.size <= maxBytes) {
          return {
            blob: firstBlob,
            sizeBytes: firstBlob.size,
            sizeKB: Number((firstBlob.size / 1024).toFixed(2)),
            quality: qStart,
            scale: scale,
            width: workCanvas.width,
            height: workCanvas.height,
            hitTarget: !maxBytes || firstBlob.size <= maxBytes
          };
        }

        if (fmt === 'image/png') {
          return {
            blob: firstBlob,
            sizeBytes: firstBlob.size,
            sizeKB: Number((firstBlob.size / 1024).toFixed(2)),
            quality: 1,
            scale: scale,
            width: workCanvas.width,
            height: workCanvas.height,
            hitTarget: false
          };
        }

        // Binary search quality in [0.12, qStart]
        var lo = 0.12;
        var hi = qStart;
        var bestBlob = null;
        var bestQ = lo;
        var step = 0;

        function nextQStep(low, high) {
          if (step >= 7) {
            if (bestBlob) {
              return Promise.resolve({
                blob: bestBlob,
                sizeBytes: bestBlob.size,
                sizeKB: Number((bestBlob.size / 1024).toFixed(2)),
                quality: Number(bestQ.toFixed(3)),
                scale: scale,
                width: workCanvas.width,
                height: workCanvas.height,
                hitTarget: true
              });
            }
            return canvasToBlobAsync(workCanvas, fmt, 0.12, customToBlobFn).then(function (minBlob) {
              return {
                blob: minBlob,
                sizeBytes: minBlob.size,
                sizeKB: Number((minBlob.size / 1024).toFixed(2)),
                quality: 0.12,
                scale: scale,
                width: workCanvas.width,
                height: workCanvas.height,
                hitTarget: minBlob.size <= maxBytes
              };
            });
          }
          step += 1;
          var mid = Number(((low + high) / 2).toFixed(3));
          return canvasToBlobAsync(workCanvas, fmt, mid, customToBlobFn).then(function (b) {
            if (b.size <= maxBytes) {
              bestBlob = b;
              bestQ = mid;
              return nextQStep(mid, high);
            }
            return nextQStep(low, mid);
          });
        }

        return nextQStep(lo, hi);
      });
    }

    var scaleAttempt = 0;
    var currentScale = 1;
    var currentCanvas = canvas;

    function tryDownscaleLoop() {
      return runScale(currentCanvas, currentScale).then(function (res) {
        if (!maxBytes || res.hitTarget || scaleAttempt >= 6) {
          return res;
        }
        if (currentCanvas.width <= 48 || currentCanvas.height <= 48) {
          return res;
        }
        scaleAttempt += 1;
        var ratio = Math.sqrt(maxBytes / Math.max(1, res.sizeBytes)) * 0.9;
        ratio = clamp(ratio, 0.42, 0.88);
        currentScale = Number((currentScale * ratio).toFixed(4));
        var nextW = Math.max(48, Math.round(canvas.width * currentScale));
        var nextH = Math.max(48, Math.round(canvas.height * currentScale));
        currentCanvas = createScaledCanvas(canvas, nextW, nextH);
        return tryDownscaleLoop();
      });
    }

    return tryDownscaleLoop();
  }

  function asciiBytes(str) {
    var arr = new Uint8Array(str.length);
    for (var i = 0; i < str.length; i++) {
      arr[i] = str.charCodeAt(i) & 0xff;
    }
    return arr;
  }

  function pad10(num) {
    var s = String(Math.max(0, Math.floor(num)));
    while (s.length < 10) s = '0' + s;
    return s;
  }

  function concatByteArrays(chunks) {
    var total = 0;
    for (var i = 0; i < chunks.length; i++) {
      total += chunks[i].length;
    }
    var out = new Uint8Array(total);
    var offset = 0;
    for (var j = 0; j < chunks.length; j++) {
      out.set(chunks[j], offset);
      offset += chunks[j].length;
    }
    return out;
  }

  /**
   * Pure-JS Zero-Dependency PDF 1.4 Byte Builder.
   * Supports A4 Portrait, A4 Landscape, US Letter, and ID Card Actual Size (85.6mm wide on A4).
   */
  function buildPdfBytes(jpegUint8Array, imgW, imgH, opts) {
    var o = opts || {};
    var paper = o.paper || 'a4-portrait';
    var page = PAPER_SIZES_PT[paper] || PAPER_SIZES_PT['a4-portrait'];
    var pageW = page.w;
    var pageH = page.h;
    var marginMm = clamp(Number(o.marginMm != null ? o.marginMm : 10), 0, 50);
    var mmToPt = 72 / 25.4;
    var marginPt = marginMm * mmToPt;

    var wPx = Math.max(1, Math.round(Number(imgW) || 1));
    var hPx = Math.max(1, Math.round(Number(imgH) || 1));
    var jpegBytes = jpegUint8Array instanceof Uint8Array
      ? jpegUint8Array
      : new Uint8Array(jpegUint8Array || []);

    var availW = Math.max(20, pageW - marginPt * 2);
    var availH = Math.max(20, pageH - marginPt * 2);
    var drawW, drawH;

    if (paper === 'id-actual') {
      // Actual CR80 ID card width: 85.6mm = 242.6457 pt centered on A4
      var idWidthPt = 85.6 * mmToPt;
      var targetScale = idWidthPt / wPx;
      drawW = idWidthPt;
      drawH = hPx * targetScale;
      if (drawH > availH || drawW > availW) {
        var clampScale = Math.min(availW / drawW, availH / drawH);
        drawW *= clampScale;
        drawH *= clampScale;
      }
    } else {
      var fitScale = Math.min(availW / wPx, availH / hPx);
      drawW = wPx * fitScale;
      drawH = hPx * fitScale;
    }

    var drawX = (pageW - drawW) / 2;
    var drawY = (pageH - drawH) / 2;

    var contentStream =
      'q\n' +
      drawW.toFixed(2) + ' 0 0 ' + drawH.toFixed(2) + ' ' +
      drawX.toFixed(2) + ' ' + drawY.toFixed(2) + ' cm\n' +
      '/Im0 Do\n' +
      'Q\n';

    var chunks = [];
    var bytePos = 0;
    var offsets = [0]; // index 0 unused; 1..5 are PDF objects

    function pushBytes(u8) {
      chunks.push(u8);
      bytePos += u8.length;
    }

    function pushAscii(str) {
      pushBytes(asciiBytes(str));
    }

    // Binary comment marker (4 high-bit bytes per PDF 1.4 spec)
    pushBytes(new Uint8Array([
      0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x34, 0x0a,
      0x25, 0xe2, 0xe3, 0xcf, 0xd3, 0x0a
    ]));

    // Object 1: Catalog
    offsets.push(bytePos);
    pushAscii('1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n');

    // Object 2: Pages
    offsets.push(bytePos);
    pushAscii('2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n');

    // Object 3: Page
    offsets.push(bytePos);
    pushAscii(
      '3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 ' +
      pageW.toFixed(2) + ' ' + pageH.toFixed(2) +
      '] /Resources << /XObject << /Im0 4 0 R >> >> /Contents 5 0 R >>\nendobj\n'
    );

    // Object 4: DCTDecode JPEG Image XObject
    offsets.push(bytePos);
    pushAscii(
      '4 0 obj\n<< /Type /XObject /Subtype /Image /Width ' + wPx +
      ' /Height ' + hPx +
      ' /ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode /Length ' +
      jpegBytes.length + ' >>\nstream\n'
    );
    pushBytes(jpegBytes);
    pushAscii('\nendstream\nendobj\n');

    // Object 5: Page Content Stream
    offsets.push(bytePos);
    pushAscii(
      '5 0 obj\n<< /Length ' + contentStream.length + ' >>\nstream\n' +
      contentStream +
      'endstream\nendobj\n'
    );

    // Cross-reference table
    var xrefOffset = bytePos;
    var xrefStr = 'xref\n0 6\n0000000000 65535 f \n';
    for (var i = 1; i <= 5; i++) {
      xrefStr += pad10(offsets[i]) + ' 00000 n \n';
    }
    pushAscii(xrefStr);

    // Trailer + startxref + EOF
    pushAscii(
      'trailer\n<< /Size 6 /Root 1 0 R >>\nstartxref\n' +
      xrefOffset + '\n%%EOF\n'
    );

    return concatByteArrays(chunks);
  }

  function buildPdfBlob(jpegUint8Array, imgW, imgH, opts) {
    var bytes = buildPdfBytes(jpegUint8Array, imgW, imgH, opts);
    return new Blob([bytes], { type: 'application/pdf' });
  }

  return {
    SIG_PRESETS: SIG_PRESETS,
    PAPER_SIZES_PT: PAPER_SIZES_PT,
    computeLayout: computeLayout,
    applySignatureCleaner: applySignatureCleaner,
    renderComposition: renderComposition,
    encodeToTargetKB: encodeToTargetKB,
    buildPdfBytes: buildPdfBytes,
    buildPdfBlob: buildPdfBlob
  };
});
