use pyo3::exceptions::PyValueError;
use pyo3::prelude::*;
use pyo3::pybacked::PyBackedStr;
use pyo3::types::{PyList, PyString, PyTuple};
use rpp_parser::parser::{parse_element, Child, Element, MAX_DEPTH};
use rpp_parser::serialize::serialize_to_string;

fn to_python<'py>(
    tree: &Element<'_>,
    node_type: &Bound<'py, PyAny>,
) -> PyResult<Bound<'py, PyAny>> {
    let py = node_type.py();
    let children = PyList::empty(py);
    for child in &tree.children {
        match child {
            Child::Element(element) => children.append(to_python(element, node_type)?)?,
            Child::Line(fields) => children.append(PyList::new(py, fields)?)?,
            Child::Text(text) => children.append(format!("|{text}"))?,
        }
    }
    node_type.call1((tree.tag, PyTuple::new(py, &tree.attr)?, children))
}

fn validate_line(text: &str) -> PyResult<()> {
    if text.contains(['\r', '\n', '\0']) {
        return Err(PyValueError::new_err(
            "RPP fields cannot contain a line break or NUL",
        ));
    }
    Ok(())
}

fn validate_field(text: &str) -> PyResult<()> {
    validate_line(text)?;
    if (text.starts_with(['"', '\'', '`', '<', '>', '|']) || text.contains([' ', '\t']))
        && ['"', '\'', '`']
            .into_iter()
            .all(|quote| text.contains(quote))
    {
        return Err(PyValueError::new_err(format!(
            "RPP cannot quote a field containing all three delimiters: {text:?}"
        )));
    }
    Ok(())
}

fn fields(value: Bound<'_, PyAny>) -> PyResult<Vec<PyBackedStr>> {
    let fields: Vec<PyBackedStr> = value.extract()?;
    for field in &fields {
        validate_field(field)?;
    }
    Ok(fields)
}

struct Node {
    tag: PyBackedStr,
    attrib: Vec<PyBackedStr>,
    children: Vec<Row>,
}

enum Row {
    Block(Node),
    Fields(Vec<PyBackedStr>),
    Text(PyBackedStr),
}

impl Node {
    fn from_python(value: &Bound<'_, PyAny>, depth: usize) -> PyResult<Self> {
        if depth >= MAX_DEPTH {
            return Err(PyValueError::new_err("RPP block nesting limit exceeded"));
        }
        let tag: PyBackedStr = value.getattr("tag")?.extract()?;
        validate_line(&tag)?;
        if tag.is_empty()
            || tag.contains([' ', '\t', '<', '>'])
            || tag.starts_with(['"', '\'', '`'])
        {
            return Err(PyValueError::new_err(format!(
                "Invalid RPP block tag: {tag:?}"
            )));
        }
        let attrib = fields(value.getattr("attrib")?)?;
        let mut children = Vec::new();
        for child in value.getattr("children")?.try_iter()? {
            let child = child?;
            let row = if child.is_instance_of::<PyList>() {
                let row_fields = fields(child)?;
                if row_fields.is_empty() {
                    return Err(PyValueError::new_err("RPP field rows cannot be empty"));
                }
                Row::Fields(row_fields)
            } else if child.is_instance_of::<PyString>() {
                let text: PyBackedStr = child.extract()?;
                validate_line(&text)?;
                if !text.starts_with('|') {
                    return Err(PyValueError::new_err("Raw RPP rows must start with a pipe"));
                }
                Row::Text(text)
            } else {
                Row::Block(Self::from_python(&child, depth + 1)?)
            };
            children.push(row);
        }
        Ok(Self {
            tag,
            attrib,
            children,
        })
    }

    fn borrow(&self) -> Element<'_> {
        Element {
            tag: &self.tag,
            attr: self.attrib.iter().map(|x| &**x).collect(),
            children: self
                .children
                .iter()
                .map(|row| match row {
                    Row::Block(block) => Child::Element(block.borrow()),
                    Row::Fields(fields) => Child::Line(fields.iter().map(|x| &**x).collect()),
                    Row::Text(text) => Child::Text(&text[1..]),
                })
                .collect(),
        }
    }
}

#[pyfunction]
fn loads<'py>(node_type: &Bound<'py, PyAny>, text: &str) -> PyResult<Bound<'py, PyAny>> {
    let text = text.strip_prefix('\u{feff}').unwrap_or(text);
    if text.contains('\0') {
        return Err(PyValueError::new_err("RPP text contains NUL"));
    }
    let tree = parse_element(text).map_err(|err| {
        PyValueError::new_err(format!(
            "Invalid RPP near UTF-8 byte {} ({:?})",
            text.len() - err.input.len(),
            err.code
        ))
    })?;
    to_python(&tree, node_type)
}

#[pyfunction]
fn dumps(value: &Bound<'_, PyAny>) -> PyResult<String> {
    let tree = Node::from_python(value, 0)?;
    Ok(serialize_to_string(&tree.borrow()))
}

#[pymodule]
fn _rpp_native(module: &Bound<'_, PyModule>) -> PyResult<()> {
    module.add_function(wrap_pyfunction!(loads, module)?)?;
    module.add_function(wrap_pyfunction!(dumps, module)?)?;
    Ok(())
}
