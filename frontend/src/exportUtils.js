import * as XLSX from 'xlsx'
import jsPDF from 'jspdf'

let html2canvasModule = null
async function getHtml2Canvas() {
  if (!html2canvasModule) html2canvasModule = (await import('html2canvas')).default
  return html2canvasModule
}

function formatTime() {
  const d = new Date()
  const pad = (n) => n.toString().padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function buildCategoryRows(categorySummary) {
  const rows = []
  for (const [key, cat] of Object.entries(categorySummary || {})) {
    rows.push({
      '分类': `${cat.icon || ''} ${cat.name || key}`,
      '数量': cat.count || 0,
      '描述': cat.description || ''
    })
  }
  return rows
}

function buildDetectionRows(detections) {
  return (detections || []).map(d => ({
    '物品名称': d.class_name_zh || d.class_name || '',
    '英文名': d.class_name || '',
    '置信度': d.confidence ? (d.confidence * 100).toFixed(1) + '%' : '',
    '分类': d.category_info?.name || d.category || '',
    '分类建议': d.category_info?.description || ''
  }))
}

export function exportImageExcel(result) {
  const wb = XLSX.utils.book_new()

  const summaryData = buildCategoryRows(result.category_summary)
  const ws1 = XLSX.utils.json_to_sheet(summaryData)
  ws1['!cols'] = [{ wch: 20 }, { wch: 10 }, { wch: 40 }]
  XLSX.utils.book_append_sheet(wb, ws1, '分类汇总')

  const detailData = buildDetectionRows(result.detections)
  const ws2 = XLSX.utils.json_to_sheet(detailData)
  ws2['!cols'] = [{ wch: 16 }, { wch: 20 }, { wch: 10 }, { wch: 14 }, { wch: 30 }]
  XLSX.utils.book_append_sheet(wb, ws2, '检测明细')

  const filename = `垃圾分类检测报告_${formatTime().replace(/[: ]/g, '_')}.xlsx`
  XLSX.writeFile(wb, filename)
}

export function exportBatchExcel(result) {
  const wb = XLSX.utils.book_new()

  const overviewRow = [{
    '检测时间': formatTime(),
    '图片总数': result.total_files,
    '成功数': result.success_count,
    '失败数': result.fail_count,
    '识别物品总数': result.total_count
  }]
  const ws0 = XLSX.utils.json_to_sheet(overviewRow)
  ws0['!cols'] = [{ wch: 20 }, { wch: 10 }, { wch: 10 }, { wch: 10 }, { wch: 14 }]
  XLSX.utils.book_append_sheet(wb, ws0, '概览')

  const summaryData = buildCategoryRows(result.category_summary)
  const ws1 = XLSX.utils.json_to_sheet(summaryData)
  ws1['!cols'] = [{ wch: 20 }, { wch: 10 }, { wch: 40 }]
  XLSX.utils.book_append_sheet(wb, ws1, '分类汇总')

  const allDetails = []
  for (const item of (result.results || [])) {
    if (item.error) {
      allDetails.push({
        '文件名': item.filename,
        '物品名称': '-',
        '置信度': '-',
        '分类': '检测失败',
        '分类建议': item.error
      })
    } else {
      for (const d of (item.detections || [])) {
        allDetails.push({
          '文件名': item.filename,
          '物品名称': d.class_name_zh || d.class_name || '',
          '置信度': d.confidence ? (d.confidence * 100).toFixed(1) + '%' : '',
          '分类': d.category_info?.name || d.category || '',
          '分类建议': d.category_info?.description || ''
        })
      }
    }
  }
  const ws2 = XLSX.utils.json_to_sheet(allDetails)
  ws2['!cols'] = [{ wch: 24 }, { wch: 16 }, { wch: 10 }, { wch: 14 }, { wch: 30 }]
  XLSX.utils.book_append_sheet(wb, ws2, '逐图明细')

  const filename = `批量检测报告_${formatTime().replace(/[: ]/g, '_')}.xlsx`
  XLSX.writeFile(wb, filename)
}

export function exportVideoExcel(result) {
  const wb = XLSX.utils.book_new()

  const overviewRow = [{
    '检测时间': formatTime(),
    '视频时长': result.duration_str || `${result.duration}s`,
    '总帧数': result.total_frames,
    '检测帧数': result.sampled_frames,
    '采样间隔': `每${result.sample_interval}帧`,
    '识别物品总数': result.total_count
  }]
  const ws0 = XLSX.utils.json_to_sheet(overviewRow)
  ws0['!cols'] = [{ wch: 20 }, { wch: 12 }, { wch: 10 }, { wch: 10 }, { wch: 12 }, { wch: 14 }]
  XLSX.utils.book_append_sheet(wb, ws0, '概览')

  const summaryData = buildCategoryRows(result.category_summary)
  const ws1 = XLSX.utils.json_to_sheet(summaryData)
  ws1['!cols'] = [{ wch: 20 }, { wch: 10 }, { wch: 40 }]
  XLSX.utils.book_append_sheet(wb, ws1, '分类汇总')

  const timelineData = []
  for (const frame of (result.timeline || [])) {
    for (const d of (frame.detections || [])) {
      timelineData.push({
        '时间': frame.time_str,
        '帧序号': frame.frame,
        '物品名称': d.class_name_zh || d.class_name || '',
        '置信度': d.confidence ? (d.confidence * 100).toFixed(1) + '%' : '',
        '分类': d.category_info?.name || d.category || ''
      })
    }
  }
  const ws2 = XLSX.utils.json_to_sheet(timelineData)
  ws2['!cols'] = [{ wch: 14 }, { wch: 10 }, { wch: 16 }, { wch: 10 }, { wch: 14 }]
  XLSX.utils.book_append_sheet(wb, ws2, '时间线明细')

  const filename = `视频检测报告_${formatTime().replace(/[: ]/g, '_')}.xlsx`
  XLSX.writeFile(wb, filename)
}

function drawPdfHeader(doc) {
  doc.setFillColor(15, 23, 42)
  doc.rect(0, 0, 210, 35, 'F')
  doc.setTextColor(56, 189, 248)
  doc.setFontSize(20)
  doc.text('Intelligent Garbage Classification Report', 105, 16, { align: 'center' })
  doc.setFontSize(11)
  doc.setTextColor(148, 163, 184)
  doc.text(formatTime(), 105, 27, { align: 'center' })
  doc.setTextColor(0, 0, 0)
}

function drawCategoryBar(doc, x, y, width, name, count, total, color) {
  const ratio = total > 0 ? count / total : 0
  const barW = Math.max(ratio * width, 2)

  doc.setFillColor(30, 41, 59)
  doc.roundedRect(x, y, width, 10, 2, 2, 'F')

  const r = parseInt(color.slice(1, 3), 16)
  const g = parseInt(color.slice(3, 5), 16)
  const b = parseInt(color.slice(5, 7), 16)
  doc.setFillColor(r, g, b)
  doc.roundedRect(x, y, barW, 10, 2, 2, 'F')

  doc.setFontSize(9)
  doc.setTextColor(226, 232, 240)
  doc.text(`${name}  ${count} (${(ratio * 100).toFixed(1)}%)`, x + 4, y + 7)
}

export async function exportImagePDF(result, chartElement) {
  const doc = new jsPDF()
  drawPdfHeader(doc)

  let y = 45
  doc.setFontSize(14)
  doc.setTextColor(226, 232, 240)
  doc.text('Classification Summary', 14, y)

  y += 10
  const total = result.total_count || 1
  const summary = result.category_summary || {}
  const catEntries = Object.entries(summary).sort((a, b) => b[1].count - a[1].count)

  for (const [key, cat] of catEntries) {
    drawCategoryBar(doc, 14, y, 180, `${cat.icon || ''} ${cat.name}`, cat.count, total, cat.color || '#38bdf8')
    y += 16
  }

  if (chartElement) {
    try {
      const html2canvas = await getHtml2Canvas()
      const canvas = await html2canvas(chartElement, {
        backgroundColor: '#0f172a',
        scale: 2,
        logging: false
      })
      const imgData = canvas.toDataURL('image/jpeg', 0.85)
      const imgW = 180
      const imgH = (canvas.height / canvas.width) * imgW
      if (y + imgH + 10 > 280) {
        doc.addPage()
        y = 20
      }
      doc.addImage(imgData, 'JPEG', 14, y, imgW, imgH)
      y += imgH + 10
    } catch (e) {
      console.error('图表截图失败:', e)
    }
  }

  if (y + 20 > 280) {
    doc.addPage()
    y = 20
  }
  doc.setFontSize(14)
  doc.setTextColor(226, 232, 240)
  doc.text('Detection Details', 14, y)
  y += 8

  doc.setFontSize(9)
  doc.setFillColor(30, 41, 59)
  doc.rect(14, y, 180, 8, 'F')
  doc.setTextColor(148, 163, 184)
  doc.text('Item', 16, y + 6)
  doc.text('Confidence', 80, y + 6)
  doc.text('Category', 120, y + 6)
  doc.text('Advice', 155, y + 6)
  y += 10

  for (const d of (result.detections || [])) {
    if (y > 275) {
      doc.addPage()
      y = 20
    }
    doc.setTextColor(226, 232, 240)
    doc.text(d.class_name_zh || d.class_name || '', 16, y + 5)
    doc.text(d.confidence ? (d.confidence * 100).toFixed(1) + '%' : '', 80, y + 5)
    doc.text(d.category_info?.name || d.category || '', 120, y + 5)
    doc.setFontSize(7)
    doc.text(d.category_info?.description || '', 155, y + 5, { maxWidth: 38 })
    doc.setFontSize(9)
    y += 8
  }

  doc.setFillColor(15, 23, 42)
  doc.rect(0, 287, 210, 10, 'F')
  doc.setFontSize(8)
  doc.setTextColor(100, 116, 139)
  doc.text('Powered by ConvNeXt Deep Learning Model', 105, 293, { align: 'center' })

  const filename = `垃圾分类检测报告_${formatTime().replace(/[: ]/g, '_')}.pdf`
  doc.save(filename)
}

export async function exportBatchPDF(result, chartElement) {
  const doc = new jsPDF()
  drawPdfHeader(doc)

  let y = 45
  doc.setFontSize(12)
  doc.setTextColor(148, 163, 184)
  doc.text(`Total: ${result.total_files} images | Success: ${result.success_count} | Items: ${result.total_count}`, 14, y)

  y += 12
  doc.setFontSize(14)
  doc.setTextColor(226, 232, 240)
  doc.text('Classification Summary', 14, y)
  y += 8

  const total = result.total_count || 1
  const summary = result.category_summary || {}
  const catEntries = Object.entries(summary).sort((a, b) => b[1].count - a[1].count)

  for (const [key, cat] of catEntries) {
    drawCategoryBar(doc, 14, y, 180, `${cat.icon || ''} ${cat.name}`, cat.count, total, cat.color || '#38bdf8')
    y += 16
  }

  if (chartElement) {
    try {
      const html2canvas = await getHtml2Canvas()
      const canvas = await html2canvas(chartElement, {
        backgroundColor: '#0f172a',
        scale: 2,
        logging: false
      })
      const imgData = canvas.toDataURL('image/jpeg', 0.85)
      const imgW = 180
      const imgH = (canvas.height / canvas.width) * imgW
      if (y + imgH + 10 > 280) {
        doc.addPage()
        y = 20
      }
      doc.addImage(imgData, 'JPEG', 14, y, imgW, imgH)
      y += imgH + 10
    } catch (e) {
      console.error('图表截图失败:', e)
    }
  }

  if (y + 20 > 280) {
    doc.addPage()
    y = 20
  }
  doc.setFontSize(14)
  doc.setTextColor(226, 232, 240)
  doc.text('Per-Image Details', 14, y)
  y += 8

  doc.setFontSize(9)
  doc.setFillColor(30, 41, 59)
  doc.rect(14, y, 180, 8, 'F')
  doc.setTextColor(148, 163, 184)
  doc.text('Filename', 16, y + 6)
  doc.text('Items', 90, y + 6)
  doc.text('Category', 110, y + 6)
  doc.text('Confidence', 155, y + 6)
  y += 10

  for (const item of (result.results || [])) {
    if (item.error) {
      if (y > 275) { doc.addPage(); y = 20 }
      doc.setTextColor(248, 113, 113)
      doc.text(`${item.filename} - Error: ${item.error}`, 16, y + 5)
      y += 8
      continue
    }
    for (const d of (item.detections || [])) {
      if (y > 275) { doc.addPage(); y = 20 }
      doc.setTextColor(226, 232, 240)
      doc.text(item.filename || '', 16, y + 5, { maxWidth: 70 })
      doc.text(d.class_name_zh || '', 90, y + 5)
      doc.text(d.category_info?.name || d.category || '', 110, y + 5)
      doc.text(d.confidence ? (d.confidence * 100).toFixed(1) + '%' : '', 155, y + 5)
      y += 7
    }
  }

  doc.setFillColor(15, 23, 42)
  doc.rect(0, 287, 210, 10, 'F')
  doc.setFontSize(8)
  doc.setTextColor(100, 116, 139)
  doc.text('Powered by ConvNeXt Deep Learning Model', 105, 293, { align: 'center' })

  const filename = `批量检测报告_${formatTime().replace(/[: ]/g, '_')}.pdf`
  doc.save(filename)
}

export async function exportVideoPDF(result, chartElement) {
  const doc = new jsPDF()
  drawPdfHeader(doc)

  let y = 45
  doc.setFontSize(12)
  doc.setTextColor(148, 163, 184)
  doc.text(
    `Duration: ${result.duration_str || result.duration + 's'} | Frames: ${result.sampled_frames}/${result.total_frames} | Items: ${result.total_count}`,
    14, y
  )

  y += 12
  doc.setFontSize(14)
  doc.setTextColor(226, 232, 240)
  doc.text('Classification Summary', 14, y)
  y += 8

  const total = result.total_count || 1
  const summary = result.category_summary || {}
  const catEntries = Object.entries(summary).sort((a, b) => b[1].count - a[1].count)

  for (const [key, cat] of catEntries) {
    drawCategoryBar(doc, 14, y, 180, `${cat.icon || ''} ${cat.name}`, cat.count, total, cat.color || '#38bdf8')
    y += 16
  }

  if (chartElement) {
    try {
      const html2canvas = await getHtml2Canvas()
      const canvas = await html2canvas(chartElement, {
        backgroundColor: '#0f172a',
        scale: 2,
        logging: false
      })
      const imgData = canvas.toDataURL('image/jpeg', 0.85)
      const imgW = 180
      const imgH = (canvas.height / canvas.width) * imgW
      if (y + imgH + 10 > 280) {
        doc.addPage()
        y = 20
      }
      doc.addImage(imgData, 'JPEG', 14, y, imgW, imgH)
      y += imgH + 10
    } catch (e) {
      console.error('图表截图失败:', e)
    }
  }

  if (y + 20 > 280) {
    doc.addPage()
    y = 20
  }
  doc.setFontSize(14)
  doc.setTextColor(226, 232, 240)
  doc.text('Timeline Details', 14, y)
  y += 8

  doc.setFontSize(9)
  doc.setFillColor(30, 41, 59)
  doc.rect(14, y, 180, 8, 'F')
  doc.setTextColor(148, 163, 184)
  doc.text('Time', 16, y + 6)
  doc.text('Frame', 40, y + 6)
  doc.text('Item', 60, y + 6)
  doc.text('Category', 110, y + 6)
  doc.text('Confidence', 155, y + 6)
  y += 10

  for (const frame of (result.timeline || [])) {
    for (const d of (frame.detections || [])) {
      if (y > 275) { doc.addPage(); y = 20 }
      doc.setTextColor(226, 232, 240)
      doc.text(frame.time_str || '', 16, y + 5)
      doc.text(String(frame.frame), 40, y + 5)
      doc.text(d.class_name_zh || '', 60, y + 5)
      doc.text(d.category_info?.name || d.category || '', 110, y + 5)
      doc.text(d.confidence ? (d.confidence * 100).toFixed(1) + '%' : '', 155, y + 5)
      y += 7
    }
  }

  doc.setFillColor(15, 23, 42)
  doc.rect(0, 287, 210, 10, 'F')
  doc.setFontSize(8)
  doc.setTextColor(100, 116, 139)
  doc.text('Powered by ConvNeXt Deep Learning Model', 105, 293, { align: 'center' })

  const filename = `视频检测报告_${formatTime().replace(/[: ]/g, '_')}.pdf`
  doc.save(filename)
}
